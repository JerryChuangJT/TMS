from flask import Blueprint, jsonify, request
from werkzeug.utils import secure_filename
import logging

from datetime import datetime
import os
import json

import db.create_db as CreateDB
import db.query_db as QueryDB
import services.utilities as Utilities
import services.analysis_testplan as AnalysisTP


BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TESTPLAN_FOLDER = os.path.join(BASE_DIR, "testplan")
TMP_FOLDER = os.path.join(TESTPLAN_FOLDER, "tmp")
ALLOWED_EXTENSIONS = {"xlsm", "xlsx", "xls"}
os.makedirs(TMP_FOLDER, exist_ok=True)


# ------------------------------------------------------
# Functions
# ------------------------------------------------------
''' used in upload_testplan '''
### Check testplan_name existence in database.
def db_testplan_name_exist(testplan_name:str)->bool:
    exist_testplan_names:list = QueryDB.get_exist_testplan_names()
    if -1 in exist_testplan_names:              
        return False
    if testplan_name in exist_testplan_names:   
        return False
    return True

''' used in get_columnlist '''
### Analyze testplan file to get all column names.
def get_columnname_list(file_path:str)->list:
    excel_file = AnalysisTP.Get_DataObject(file_path)
    sheet_cn_rows:dict = AnalysisTP.Get_AllSheetHeaderRows_byAnalysis(excel_file)
    all_column_names = AnalysisTP.Get_AllHeaderNames(excel_file, sheet_cn_rows)
    return all_column_names

''' used in verify_testplan '''
### Get customer name by project name.
def db_get_customer(project_name:str)->str:
    return QueryDB.get_customer(project_name)

### Analyze testplan file to get test case count result.
def testplan_casecount_result(customer:str, orig_filename:str, file_path:str, mapping_column:dict)->dict:
    excel_file = AnalysisTP.Get_DataObject(file_path)

    ### Step1: Get sheet header row number.
    ### sheet_header_rows = {"Sheet1": 3, "Sheet2": 5, ...}
    sheet_header_rows:dict = AnalysisTP.Get_AllSheetHeaderRows_byTarget(excel_file, mapping_column["CaseID"])

    ### Step2: Get sheet dataframes by header row.
    ### sheet_dataframe = {"Sheet1": df1, "Sheet2": df2, ...}
    sheet_dataframe:dict = AnalysisTP.Get_AllSheet_DataFrames(excel_file, sheet_header_rows)

    ### Step3: Get sheet column header name.
    ### sheet_header_columnname: {"Sheet1": {"CaseID": "TestCaseID", ...}, "Sheet2": {...}, ...}
    sheet_header_columnnames:dict = AnalysisTP.Get_AllSheet_MappingHeaderName(sheet_dataframe, mapping_column)

    ### Step4: Check each sheet dataframe and extract test cases.
    ### sheets_result: {"Sheet1": {"status": "success", "message": "", "count": 100, "data":[]}, "Sheet2": {...}, ...}
    sheets_result:dict = AnalysisTP.Get_AllSheet_CaseDataJson(customer, orig_filename, sheet_dataframe, sheet_header_columnnames, sheet_header_rows)

    ###　Add column_row and column_mapping to sheets_result.
    ### sheets_result: {"Sheet1": {"status": "success", "message": "", "count": 100, "data":[], "column_row":3, "column_mapping":{...}}, "Sheet2": {...}, ...}
    for sheet_name, column_row in sheet_header_rows.items():
        sheets_result[sheet_name]["column_row"] = column_row
        sheets_result[sheet_name]["column_mapping"] = sheet_header_columnnames[sheet_name]

    return sheets_result

### Save testplan data to json file.
### sheets_result = {"Sheet1": {"status": "success", "message": "", "count": 100, "data":[], "column_row":3, "column_mapping":{...}}, "Sheet2": {...}, ...}
def save_testplandata_json(customer, testplan_id:str, sheets_result:dict):
    ### Get json filepath.
    json_file = testplan_id.rsplit(".", 1)[0] + ".json"
    json_filepath = os.path.join(TMP_FOLDER, json_file)

    ### Get json data.
    data = {
        "customer": customer,
        "sheet":{}
    }
    for sheet_name, sheet_data in sheets_result.items():
        data["sheet"][sheet_name] = {
            "column_row": sheet_data["column_row"],
            "column_mapping": sheet_data["column_mapping"],
            "data": sheet_data["data"]
        }

    ### Save json data to file.
    with open(json_filepath, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)

### Convert sheets_result to response format.
def sheetsresult_to_response(testplan_id, sheets_result:dict)->dict:
    response = {
        "testplan_id": testplan_id,
        "result": []
    }
    for sheet_name, sheet_data in sheets_result.items():
        result = {"sheetName": sheet_name, "status:": sheet_data["status"]}
        if sheet_data["status"] == "success":
            result["count"] = sheet_data["count"]
        else:
            result["message"] = sheet_data["message"]
        response["result"].append(result)
        
    return response

''' used in save_testplan '''
### Check if user is project PL.
def db_check_project_pl(project_name:str, user:str)->bool:
    user_id:int = QueryDB.get_user_id(user)
    pl_user_ids:list = QueryDB.get_project_pl_userids(project_name)
    if user_id not in pl_user_ids:
        return False
    return True

### Move testplan file from TMP folder to customer folder.
def move_testplan_file_to_customerfolder(customer:str, testplan_id:str)->str:
    src_path = os.path.join(TMP_FOLDER, testplan_id)
    customer_folder = os.path.join(TESTPLAN_FOLDER, customer)
    os.makedirs(customer_folder, exist_ok=True)
    dest_path = os.path.join(customer_folder, testplan_id)
    return dest_path

### Insert testplan data into database by json data.
### normalize_jsondata = {"Sheet1": {"status": "success", "message": "", "count": 100, "data":[], "column_row":3, "column_mapping":{...}}, "Sheet2": {...}, ...}
def db_insert_testplandata_byjson(username:str, testplan_name:str, origtestplan_path:str, normalize_jsondata:dict, comment:str)->bool:
    customer = normalize_jsondata.get("customer", "")
    testplan_name = testplan_name
    comment = comment
    origtestplan_path = origtestplan_path
    column_mapping = Utilities.removeCaseData_from_nor_jsondata(normalize_jsondata)
    created_by = QueryDB.get_user_id(username)

    ### Insert data to table 'testplans'.
    insert_data = [customer, testplan_name, comment, origtestplan_path, json.dumps(column_mapping, ensure_ascii=False), created_by]
    if not QueryDB.insert_tesplans(insert_data):    
        return False
    
    ### Insert data to table 'testplan_data'.
    vmax_testplan_id = QueryDB.get_vmax_testplanid_testplanname(testplan_name)
    insert_data = Utilities.get_testplan_datalist(customer, vmax_testplan_id, normalize_jsondata)
    if not QueryDB.insert_testplan_data(insert_data):
        return False

    return True


# ------------------------------------------------------
# API Blueprint
# ------------------------------------------------------
testplan_bp = Blueprint("testplan", __name__)

@testplan_bp.route('/v1/upload_testplan', methods=['POST'])
def upload_testplan():
    logging.info("[upload_testplan] was called.")

    ### Check file data in request.
    if "file" not in request.files:
        return jsonify({"message": "No file part in the request."}), 400
    
    if request.files["file"].filename == "":
        return jsonify({"message": "No filename in files."}), 400
    
    if not Utilities.allowed_file(request.files["file"].filename, ALLOWED_EXTENSIONS):
        return jsonify({"message": "Invalid file type. Only xlsx, xls, xlsm are allowed."}), 400
    
    ### Check testplan_name in form data.
    ### Extract data from request.
    data_str = request.form.get("data")
    data = json.loads(data_str) if data_str else {}
    if not all(key in data for key in ["testplan_name", "method"]):
        return jsonify({"message": "'testplan_name' or 'method' is missing in data."}), 400
    
    file:object = request.files["file"]
    testplan_name:str = data.get("testplan_name")
    method:str = data.get("method").lower()

    ### Check testplan_name is not empty.
    ### Check method in form data.
    if testplan_name == "":
        return jsonify({"message": "testplan_name is empty."}), 400
    if method not in ["add", "upgrade"]:
        return jsonify({"message": "Invalid method. Only 'add' or 'upgrade' are allowed."}), 400

    ### Check testplan_name is already existed or not.
    if method == "add" and not db_testplan_name_exist(testplan_name):
        return jsonify({"message": f"Testplan name '{testplan_name}' already exists."}), 409
        
    ### Create tiem hash of file name and save file to TMP folder.
    filename_ori = secure_filename(file.filename)
    filename_new:str = Utilities.get_newname_timestamp(filename_ori)
    save_path:str = os.path.join(TMP_FOLDER, filename_new)
    file.save(save_path)

    # result = QueryDB.insert_temp_testplan_mapping(filename_new, filename_ori)
    # if not result:
    #     logging.error(f"[upload_testplan] Failed to insert testplan filename \n {filename_ori} \n {filename_new} \n into database.")
    #     return jsonify({"message": f"[temp_testplan_mapping] Failed to insert testplan filename. {filename_ori}"}), 500

    response = {
        "testplan_id": filename_new,
        "orig_filename": filename_ori
    }
    return jsonify(response), 200

@testplan_bp.route('/v1/get_columnlist', methods=['POST'])
def get_columnlist():
    logging.info("[get_columnlist] was called.")
    data = request.get_json() or {}
    testplan_id = data.get("testplan_id", None)

    ### Check testplan_id in request data.
    ### Check testplan file existence.
    if testplan_id is None:
        return jsonify({"message": "testplan_id is missing."}), 400

    file_path = os.path.join(TMP_FOLDER, testplan_id)
    if not os.path.exists(file_path):
        return jsonify({"message": f"Testplan id '{testplan_id}' does not exist."}), 404
    
    ### Analyze testplan file to get column list.
    all_column_names:list = get_columnname_list(file_path)

    return jsonify({"testplan_id": testplan_id,
                    "column_name": all_column_names}), 200

@testplan_bp.route('/v1/verify_testplan', methods=['POST'])
def verify_testplan():
    logging.info("[verify_testplan] was called.")

    ### Check required fields in request data.
    ### Extract data from request.
    data = request.get_json() or {}
    if not all(key in data for key in ["project_name", "testplan_id", "orig_filename", "mapping_column"]):
        return jsonify({"message": "'project_name', 'testplan_id', 'orig_filename' or 'mapping_column' is missing."}), 400

    project_name = data.get("project_name")
    testplan_id = data.get("testplan_id")
    orig_filename = data.get("orig_filename")
    mapping_column = data.get("mapping_column", {})

    ### Check required fields are not empty.
    ### Check required keys in mapping_column.
    if project_name == "":
        return jsonify({"message": "project_name is empty."}), 400
    if testplan_id == "":
        return jsonify({"message": "testplan_id is empty."}), 400
    if orig_filename == "":
        return jsonify({"message": "orig_filename is empty."}), 400
    if not all(key in mapping_column for key in ["CaseID", "CaseName", "Severity", "Priority", "Steps", "Results", "Tester"]):
        return jsonify({"message": "mapping_column must include 'CaseID', 'CaseName', 'Severity', 'Priority', 'Steps', 'Results', and 'Tester'."}), 400
    
    ### Check testplan file existence.
    file_path = os.path.join(TMP_FOLDER, testplan_id)
    if not os.path.exists(file_path):
        return jsonify({"message": f"Testplan id '{testplan_id}' does not exist."}), 404

    ### Analyze testplan file to verify testplan content.
    customer = db_get_customer(project_name)
    sheets_result:dict = testplan_casecount_result(customer, orig_filename, file_path, mapping_column)

    ### Save testplan data to json file.
    save_testplandata_json(customer, testplan_id, sheets_result)

    ### Prepare response data.
    response = sheetsresult_to_response(testplan_id, sheets_result)

    return jsonify(response), 200

@testplan_bp.route('/v1/save_testplan', methods=['POST'])
def save_testplan():
    logging.info("[save_testplan] was called.")
    data = request.get_json() or {}
    username = "Jerry"
    testplan_id = data.get("testplan_id", None)
    testplan_name = data.get("testplan_name", None)
    comment = data.get("comment", "")

    ### Check required fields in request data.
    if testplan_id is None:     return jsonify({"message": "testplan_id is missing."}), 400
    if testplan_name is None:   return jsonify({"message": "testplan_name is missing."}), 400

    ### Check testplan file existence.
    json_file = testplan_id.rsplit(".", 1)[0] + ".json"
    json_path = os.path.join(TMP_FOLDER, json_file)
    if not os.path.exists(json_path):
        return jsonify({"message": f"Testplan id '{testplan_id}' does not exist. Verify testplan before saving."}), 404

    ### Load testplan data from json file.
    with open(json_path, "r", encoding="utf-8") as f:
        normalize_jsondata = json.load(f)

    ### move testplan_id file to the specific customer folder.
    customer = normalize_jsondata.get("customer", "default")
    origtestplan_path = move_testplan_file_to_customerfolder(customer, testplan_id)
    if not db_insert_testplandata_byjson(username, testplan_name, origtestplan_path, normalize_jsondata, comment):
        return jsonify({"message": "Failed to save testplan data to database."}), 500
    
    return { "message": "Upload test plan successed." }, 201
    

    



