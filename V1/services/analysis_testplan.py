import pandas as pd
import json


def Get_DataObject(file_path:str)->pd.ExcelFile:
    return pd.ExcelFile(file_path)

def Get_SheetNames(excel_file:pd.ExcelFile)->list:
    return excel_file.sheet_names

def Get_SheetData(excel_file:pd.ExcelFile, sheet_name:str, header_row=0)->pd.DataFrame:
    return excel_file.parse(sheet_name, header=header_row)

'''
returns a dictionary with sheet names as keys and header row index as values.
ex: {"Sheet1": 3, "Sheet2": 5, ...}
'''
def Get_AllSheetHeaderRows_byTarget(excel_file:pd.ExcelFile, target_column:list)->dict:
    cn_rows = {}
    sheet_names = Get_SheetNames(excel_file)
    for sheet_name in sheet_names:
        sheet_df = Get_SheetData(excel_file, sheet_name, header_row=None)
        cn_rows[sheet_name] = None
        for index, row in sheet_df.iterrows():
            row_values = row.astype(str).values
            for value in row_values:
                if value.strip() in target_column:
                    cn_rows[sheet_name] = index
                    break
    return cn_rows

'''
returns a dictionary with sheet names as keys and header row index as values.
ex: {"Sheet1": 3, "Sheet2": 5, ...}
'''
def Get_AllSheetHeaderRows_byAnalysis(excel_file:pd.ExcelFile, max_rows=40)->dict:
    cn_rows = {}

    ### Get Sheet Names.
    sheet_names = Get_SheetNames(excel_file)
    for sheet_name in sheet_names:
        if sheet_name.lower() == "summary":
            continue
        
        ### Get Preview DataFrame with max_rows.
        preview = excel_file.parse(sheet_name=sheet_name, header=None, nrows=max_rows)

        ### Analyze to find the best header row.
        best_row = None
        best_score = -1
        for i, row in preview.iterrows():
            non_null_count = row.notna().sum()
            str_ratio = sum(isinstance(x, str) for x in row) / len(row)
            score = non_null_count + str_ratio  # 簡單打分
            
            if score > best_score:
                best_score = score
                best_row = i
        cn_rows[sheet_name] = best_row

    return cn_rows

'''
cn_rows = {"Sheet1": 3, "Sheet2": 5, ...}
returns a set of all column names in all sheets.
ex: {"CaseID", "CaseName", "Steps", ...}
'''
def Get_AllHeaderNames(excel_file:pd.ExcelFile, cn_rows:dict)->list:

    all_column_names = set()
    for sheet_name, header_row in cn_rows.items():
        if header_row is None:
            continue
        sheet_df = Get_SheetData(excel_file, sheet_name, header_row=header_row)
        all_column_names.update(sheet_df.columns.tolist())
    
    ### Filter out invalid column names.
    filtered_column_names = set()
    for column_name in all_column_names:
        if type(column_name) == int or len(str(column_name)) >= 40 or "Unnamed" in str(column_name):
            continue
        filtered_column_names.add(column_name)
    return list(filtered_column_names)

'''
sheet_headers = {"Sheet1": 3, "Sheet2": 5, ...}
returns a dictionary with sheet names as keys and dataframes as values.
ex: {"Sheet1": df1, "Sheet2": df2, ...}
'''
def Get_AllSheet_DataFrames(excel_file:pd.ExcelFile, sheet_headers:dict)->dict:
    sheet_dataframe:dict = {}
    for sheet_name, header_row in sheet_headers.items():
        sheet_dataframe[sheet_name] = Get_SheetData(excel_file, sheet_name, header_row=header_row)
    return sheet_dataframe

'''
sheet_dataframe = {"Sheet1": df1, "Sheet2": df2, ...}
mapping_column = {"CaseID": ["TestCaseID", "ID"], "CaseName": ["Case Name", "Name"], ...}
returns a dictionary with sheet names as keys and list of column names as values.
ex: {"Sheet1": {"CaseID": "TestCaseID", "CaseName": "CaseName" ...}, "Sheet2": {...}, ...}
'''
def Get_AllSheet_MappingHeaderName(sheet_dataframe:dict, mapping_column:dict)->dict:
    sheet_mapping_names:dict = {}
    for sheet_name, df in sheet_dataframe.items():
        column_names = {}
        for key, possible_names in mapping_column.items():
            found_name = None
            for name in possible_names:
                if name in df.columns:
                    found_name = name
                    break
            column_names[key] = found_name
        sheet_mapping_names[sheet_name] = column_names
    return sheet_mapping_names

'''
customer = "CustomerA"
orig_filename = "testplan.xlsx"
sheet_dataframe = {"Sheet1": df1, "Sheet2": df2, ...}
sheet_header_columnnames = {"Sheet1": {"CaseID": "TestCaseID", ...}, "Sheet2": {"CaseID": "TestCaseID", ...}, ...}
returns a dictionary with sheet names as keys and count results as values.
ex: {"Sheet1": {"status": "success", "message": "", "count": 100, "data":[]}, "Sheet2": {...}, ...}
'''
def Get_AllSheet_CaseDataJson(customer:str, orig_filename:str, sheet_dataframe:dict, sheet_header_columnnames:dict, sheet_header_rows:dict)->dict:
    sheet_results:dict = {}
    all_exist_caseids = set()
    for sheet_name, column_mappings in sheet_header_columnnames.items():
        ### Check CaseID, Results, Tester columns exist.
        if column_mappings["CaseID"] is None:   
            sheet_result = {
                "status": "error",
                "message": "CaseID column not found",
                "count":0,
                "data":[]
            }
            sheet_results[sheet_name] = sheet_result
            continue
        
        if column_mappings["Results"] is None:
            sheet_result = {
                "status": "error",
                "message": "Results column not found.",
                "count":0,
                "data":[]
            }
            sheet_results[sheet_name] = sheet_result
            continue

        if column_mappings["Tester"] is None:
            sheet_result = {
                "status": "error",
                "message": "Tester column not found.",
                "count":0,
                "data":[]
            }
            sheet_results[sheet_name] = sheet_result
            continue

        ### Get case datas by different customer rules.
        df = sheet_dataframe[sheet_name]
        if customer.lower() != "buffalo":
            all_exist_caseids, sheet_result = get_sheetdata_normal(all_exist_caseids, df, column_mappings, start_row_index=sheet_header_rows[sheet_name])
        else:
            sheet_result = {
                "status": "error",
                "message": "Can't read buffalo testplan",
                "count":0,
                "data":[]
            }
        
        sheet_results[sheet_name] = sheet_result

    return sheet_results

'''
all_exist_caseids:set: set of existing CaseIDs to check for duplicates across sheets.
df: pd.DataFrame of the current sheet.
column_mappings: dict of column mappings for the current sheet.
start_row_index: int, the header row index of the current sheet.
returns updated all_exist_caseids and sheet_result dict.
ex: (all_exist_caseids, {"status": "success", "message": "", "count": 100, "data":[]})
'''
def get_sheetdata_normal(all_exist_caseids:set, df:pd.DataFrame, column_mappings:dict, start_row_index:int)->dict:
    count = 0
    data = []
    for index, row in df.iterrows():
        case_id = row[column_mappings["CaseID"]]
        if isinstance(case_id, float):
            if pd.isna(case_id):
                case_id = "nan"
            else:
                case_id = str(int(case_id)).strip()
        elif isinstance(case_id, str):
            case_id = case_id.strip()
        
        result = str(row[column_mappings["Results"]]).strip()
        tester = str(row[column_mappings["Tester"]]).strip()

        case_name = row[column_mappings["CaseName"]] if column_mappings["CaseName"] is not None else "nan"
        severity = row[column_mappings["Severity"]] if column_mappings["Severity"] is not None else "nan"
        priority = row[column_mappings["Priority"]] if column_mappings["Priority"] is not None else "nan"
        steps = row[column_mappings["Steps"]] if column_mappings["Steps"] is not None else "nan"

        ### Rule 1: If there is a value in CaseID, Tester can not be empty.
        if (case_id.lower() != "nan" and case_id != "") and (tester == "" or tester == "nan"):
            error_row = index + start_row_index + 2  # +2 for header and 0-based index
            sheet_result = {
                "status": "error",    
                "message": f"Tester is empty in row:{error_row}",
                "count": 0,
                "data":[]
            }
            return all_exist_caseids, sheet_result
        
        ### Rule 2: If there is a value in Tester, CaseID can not be empty.
        if (tester != "nan" and tester != "") and (case_id == "" or case_id.lower() == "nan"):
            error_row = index + start_row_index + 2  # +2 for header and 0-based index
            sheet_result = {
                "status": "error",    
                "message": f"CaseID is empty in row:{error_row}",
                "count": 0,
                "data":[]
            }
            return all_exist_caseids, sheet_result

        ### Rule 3: CaseID should be unique.
        ### Collect data
        if case_id != "" and case_id.lower() != "nan":
            if case_id in all_exist_caseids:
                error_row = index + start_row_index + 2  # +2 for header and 0-based index
                sheet_result = {
                    "status": "error",    
                    "message": f"Duplicate CaseID found: {case_id} in row:{error_row}",
                    "count": 0,
                    "data":[]
                }
                return all_exist_caseids, sheet_result
            all_exist_caseids.add(case_id)
            count += 1
            data.append((case_id, case_name, severity, priority, steps, result, tester))
        

    sheet_result = {
                "status": "success",    
                "message": f"success",
                "count": count,
                "data":data
            }
    return all_exist_caseids, sheet_result

    
