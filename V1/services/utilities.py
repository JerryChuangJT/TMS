
from datetime import datetime
import re
import shutil

def generate_time()->str:
    return datetime.now().strftime("%Y%m%d_%H%M%S_%f")

def allowed_file(filename:str, allowed_extension:set) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in allowed_extension

"""Sanitize filename to prevent security issues."""
def init_string(text:str)->str:
    text = re.sub(r'[^\w\s\u4e00-\u9fff\u3040-\u30ff\u31f0-\u31ff\u3000-\u303f\-\.\(\)]', '_', text)
    return text.strip()

def get_newname_timestamp(filename:str)->str:
    str_time:str = generate_time()
    file_extension:str = filename.rsplit(".", 1)[1].lower()
    filename_new:str = f"{str_time}.{file_extension}"
    return filename_new

def copy_file(src_path:str, dest_path:str):
    shutil.move(src_path, dest_path)

def removeCaseData_from_nor_jsondata(normalize_jsondata:dict)->dict:
    column_mapping = {}
    for sheet_name, sheet_jsondata in normalize_jsondata["sheet"].items():
        # del sheet_jsondata["data"]
        column_mapping[sheet_name] = {
            "column_row": sheet_jsondata.get("column_row"),
            "column_mapping": sheet_jsondata.get("column_mapping")
        }
    return column_mapping

def get_testplan_datalist(customer:str, vmax_testplan_id:int, normalize_jsondata:dict)->list:
    insert_data = []
    for sheet_name, sheet_jsondata in normalize_jsondata["sheet"].items():
        for case_data in sheet_jsondata["data"]:
            del case_data[-2]   # remove Results field.
            data = (customer, vmax_testplan_id, sheet_name)+tuple(case_data)
            insert_data.append(data)
    return insert_data
