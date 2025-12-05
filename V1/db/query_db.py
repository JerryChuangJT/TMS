import db.db_conn as DbAPI
import traceback
import logging


def executeSqlCmd(sqlCmd:str, params:list)->str:
    # try:
    #     with DbAPI.get_db_conn() as conn:
    #         with conn.cursor() as cursor:
    #             cursor.execute(sqlCmd, params)
    #             # 如果是查詢語句，返回結果
    #             if sqlCmd.strip().upper().startswith("SELECT"):
    #                 return cursor.fetchall()
    #     return "None"
    
    # except Exception:
    #     traceback.print_exc()
    #     logging.error("execiteSqlCmd Failed.")
    #     return "None"
    with DbAPI.get_db_conn() as conn:
        with conn.cursor() as cursor:
            cursor.execute(sqlCmd, params)
            # 如果是查詢語句，返回結果
            if sqlCmd.strip().upper().startswith("SELECT"):
                return cursor.fetchall()
    return None

def executeSqlCmd_insertmany(sqlCmd:str, params:list)->str:
    with DbAPI.get_db_conn() as conn:
        with conn.cursor() as cursor:
            cursor.executemany(sqlCmd, params)
    return None
    
def get_exist_testplan_names()->list:
    try:
        sqlCmd = "SELECT DISTINCT testplan_name FROM testplans;"
        params = []
        rows = executeSqlCmd(sqlCmd, params)
        testplan_names = [row[0] for row in rows]
        return testplan_names
    
    except Exception:
        traceback.print_exc()
        logging.error("get_testplan_names Failed.")
        return [-1]

def get_user_id(user_name:str)->int:
    try:
        sqlCmd = "SELECT id FROM users WHERE username=%s"
        params = [user_name]
        rows = executeSqlCmd(sqlCmd, params)
        if rows and len(rows) > 0:
            return rows[0][0]
        return -1
    except Exception:
        traceback.print_exc()
        logging.error("get_user_id Failed.")
        return -1

def get_project_pl_userids(project_name:str)->list:
    try:
        sqlCmd = """
                SELECT 
                    L.leader_id 
                FROM 
                    projects P JOIN projects_leaders L 
                    ON P.id = L.project_id
                WHERE P.project_name=%s;
                """
        params = [project_name]
        rows = executeSqlCmd(sqlCmd, params)
        if rows and len(rows) > 0:
            user_ids = list(rows[0][0])
            return user_ids
        return []
    
    except Exception:
        traceback.print_exc()
        logging.error("get_project_pl_userids Failed.")
        return []
    
def get_customer(project_name:str)->str:
    try:
        sqlCmd = "SELECT customer FROM projects WHERE project_name=%s;"
        params = [project_name]
        rows = executeSqlCmd(sqlCmd, params)
        if rows and len(rows) > 0:
            customer = rows[0][0]
            return customer
        return ""
    
    except Exception:
        traceback.print_exc()
        logging.error("get_customer Failed.")
        return ""

def get_vmax_testplanid_testplanname(testplan_name:str)->str:
    try:
        sqlCmd = """
                SELECT "id"
                FROM testplans 
                WHERE "testplan_name" = %s
                ORDER BY "version" DESC 
                LIMIT 1;  
                """
        params = [testplan_name]
        rows = executeSqlCmd(sqlCmd, params)
        if rows and len(rows) > 0:
            vmax_testplan_id = rows[0][0]
            return vmax_testplan_id
        return ""
    
    except Exception:
        traceback.print_exc()
        logging.error("get_customer Failed.")
        return ""



def insert_temp_testplan_mapping(filename:str, ori_filename:str)->bool:    
    try:
        sqlCmd = """
                INSERT INTO temp_testplan_mapping (filename, ori_filename)
                VALUES (%s, %s);
                """
        params = [filename, ori_filename]
        executeSqlCmd(sqlCmd, params)
        return True
    
    except Exception:
        traceback.print_exc()
        logging.error("insert_temp_testplan_mapping Failed.")
        return False

def insert_tesplans(params:list)->bool:
    try:
        sqlCmd = """
                INSERT INTO testplans 
                (customer, testplan_name, comment, file_path , column_mapping, created_by) 
                VALUES (%s, %s, %s, %s, %s, %s);
                """
        executeSqlCmd(sqlCmd, params)
        return True
    
    except Exception:
        traceback.print_exc()
        logging.error("insert_tesplans Failed.")
        return False

def insert_testplan_data(params:list)->bool:
    try:
        sqlCmd = """
                INSERT INTO testplan_data 
                (customer, testplan_id, sheet, case_id, case_name, severity, priority, steps, tester_nickname)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s);
                """
        executeSqlCmd_insertmany(sqlCmd, params)
        return True
    
    except Exception:
        traceback.print_exc()
        logging.error("insert_testplan_data Failed.")
        return False



