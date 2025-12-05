import db.query_db as QueryDB
import traceback
import logging

"""
Create Tables:
    users, projects, projects_leaders
    testplans, projects_testplans
    tickets, tickets_testplans
"""
def createUserTable():
    try:
        sqlCmd = """
                CREATE TABLE IF not EXISTS users (
                    id SERIAL PRIMARY KEY,
                    username TEXT UNIQUE NOT NULL,
                    email TEXT UNIQUE NOT NULL,
                    password TEXT NOT NULL,
                    department TEXT NOT NULL,
                    permission TEXT NOT NULL,
                    created_at INTEGER DEFAULT EXTRACT(EPOCH FROM NOW()),
                    activate_code TEXT NOT NULL,
                    activated BOOLEAN NOT NULL
                )
                """
        QueryDB.executeSqlCmd(sqlCmd=sqlCmd, params=None)
        logging.info("createUserTable successfully.")

    except Exception:
        traceback.print_exc()
        logging.error("createUserTable failed.")

def createProjectTable():
    try:
        sqlCmd = """
                CREATE TABLE IF not EXISTS projects (
                    id SERIAL PRIMARY KEY,
                    project_name TEXT UNIQUE NOT NULL,
                    customer TEXT NOT NULL,
                    created_by INTEGER REFERENCES users(id) NOT NULL,
                    created_at INTEGER DEFAULT EXTRACT(EPOCH FROM NOW())
                )
                """
        QueryDB.executeSqlCmd(sqlCmd=sqlCmd, params=None)
        logging.info("createProjectTable successfully.")

    except Exception:
        traceback.print_exc()
        logging.error("createProjectTable failed.")

def create_ProjectLeader_Table():
    try:
        sqlCmd = """
                CREATE TABLE IF not EXISTS projects_leaders (
                    project_id INTEGER REFERENCES projects(id) NOT NULL,
                    leader_id INTEGER REFERENCES users(id) NOT NULL,
                    UNIQUE (leader_id, project_id)
                )
                """
        QueryDB.executeSqlCmd(sqlCmd=sqlCmd, params=None)
        logging.info("create_ProjectLeader_Table successfully.")

    except Exception:
        traceback.print_exc()
        logging.error("create_ProjectLeader_Table failed.")

def createTestPlanTable():
    try:
        sqlCmd = """
                CREATE TABLE IF not EXISTS testplans (
                    id SERIAL PRIMARY KEY,
                    customer TEXT NOT NULL,
                    testplan_name TEXT NOT NULL,
                    version INTEGER NOT NULL,
                    comment TEXT NOT NULL,
                    file_path TEXT NOT NULL,
                    column_mapping JSONB NOT NULL,
                    created_by INTEGER REFERENCES users(id) NOT NULL,
                    created_at INTEGER DEFAULT EXTRACT(EPOCH FROM NOW())
                )
                """
        QueryDB.executeSqlCmd(sqlCmd=sqlCmd, params=None)
        logging.info("createTestPlanTable successfully.")

    except Exception:
        traceback.print_exc()
        logging.error("createTestPlanTable failed.")

def create_ProjectTestplan_Table():
    try:
        sqlCmd = """
                CREATE TABLE IF not EXISTS projects_testplans (
                    project_id INTEGER REFERENCES projects(id) NOT NULL,
                    testplan_id INTEGER REFERENCES testplans(id) NOT NULL,
                    UNIQUE (project_id, testplan_id)
                )
                """
        QueryDB.executeSqlCmd(sqlCmd=sqlCmd, params=None)
        logging.info("create_ProjectTestplan_Table successfully.")

    except Exception:
        traceback.print_exc()
        logging.error("create_ProjectTestplan_Table failed.")

def createTicketTable():
    try:
        sqlCmd = """
                CREATE TABLE IF NOT EXISTS tickets (
                    id SERIAL PRIMARY KEY,
                    project_id INTEGER REFERENCES projects(id) NOT NULL,
                    name TEXT NOT NULL,
                    version TEXT NOT NULL,
                    release_note TEXT,
                    s_timestamp INTEGER NOT NULL,
                    e_timestamp INTEGER NOT NULL,
                    status TEXT NOT NULL,
                    finished_at INTEGER,
                    manual_locked BOOLEAN NOT NULL,
                    created_by INTEGER REFERENCES users(id) NOT NULL,
                    created_at INTEGER DEFAULT EXTRACT(EPOCH FROM NOW())
                )
                """
        QueryDB.executeSqlCmd(sqlCmd=sqlCmd, params=None)
        logging.info("createTicketTable successfully.")
    except Exception:
        traceback.print_exc()
        logging.error("createTicketTable failed.")

def create_TicketTestPlan_Table():
    try:
        sqlCmd = """
                CREATE TABLE IF not EXISTS tickets_testplans (
                    ticket_id INTEGER REFERENCES tickets(id) NOT NULL,
                    testplan_id INTEGER REFERENCES testplans(id) NOT NULL,
                    tester_mapping JSONB,
                    UNIQUE (ticket_id, testplan_id)
                )
                """
        QueryDB.executeSqlCmd(sqlCmd=sqlCmd, params=None)
        logging.info("create_TicketTestPlan_Table successfully.")
    except Exception:
        traceback.print_exc()
        logging.error("create_TicketTestPlan_Table failed.")

"""
Create Partition Tables:
    testplan_data_{customer}, 
    ticket_result_{customer}
"""
def createTestPlanDataTable():
    try:
        sqlCmd = f"""
                CREATE TABLE IF NOT EXISTS testplan_data (
                    customer TEXT NOT NULL,
                    id SERIAL,
                    PRIMARY KEY (customer, id),
                    testplan_id INTEGER REFERENCES testplans(id) NOT NULL,
                    sheet TEXT NOT NULL,
                    case_id TEXT NOT NULL,
                    case_name TEXT NOT NULL,
                    severity TEXT,
                    priority TEXT,
                    steps TEXT,
                    tester_nickname TEXT
                ) PARTITION BY LIST (customer);
                """
        QueryDB.executeSqlCmd(sqlCmd=sqlCmd, params=None)
        logging.info(f"createTestPlanDataTable successfully.")
        
    except Exception:
        traceback.print_exc()
        logging.error(f"createTestPlanDataTable failed.")

def createTicketResulTable():
    try:
        sqlCmd = f"""
                CREATE TABLE IF NOT EXISTS ticket_result (
                    customer TEXT NOT NULL,
                    id BIGINT GENERATED ALWAYS AS IDENTITY,
                    PRIMARY KEY (customer, id),
                    ticket_id INTEGER REFERENCES tickets(id) NOT NULL,
                    testplan_id INTEGER REFERENCES testplans(id) NOT NULL,
                    case_id TEXT NOT NULL,
                    result TEXT,
                    comments TEXT,
                    created_result_by INTEGER REFERENCES users(id) NOT NULL,
                    created_result_at INTEGER
                ) PARTITION BY LIST (customer)
                """
        QueryDB.executeSqlCmd(sqlCmd=sqlCmd, params=None)
        logging.info(f"createTicketResulTable successfully.")

    except Exception:
        traceback.print_exc()
        logging.error(f"createTicketResulTable failed.")

"""
Create Trigger Functions:   create_customer_partition_tables()
Create Tigger AFTER INSERT projects:    trg_insert_projects_data --> create_customer_partition_tables()
"""
def createTriggerFunction_InsertProject():
    try:
        sqlCmd = f"""
                CREATE OR REPLACE FUNCTION create_customer_partition_tables()
                RETURNS TRIGGER AS $$
                DECLARE
                    v_vendor TEXT := NEW.customer;
                    partition1 TEXT;
                    partition2 TEXT;
                BEGIN
                    -- testplan_data partition name
                    partition1 := format('testplan_data_%I', v_vendor);
                    partition2 := format('ticket_result_%I', v_vendor);

                    -- 建立 testplan_data partition
                    EXECUTE format(
                        'CREATE TABLE IF NOT EXISTS %I PARTITION OF testplan_data
                        FOR VALUES IN (%L);',
                        partition1, v_vendor
                    );

                    -- 建立 ticket_result partition
                    EXECUTE format(
                        'CREATE TABLE IF NOT EXISTS %I PARTITION OF ticket_result
                        FOR VALUES IN (%L);',
                        partition2, v_vendor
                    );

                    RETURN NEW;
                END;
                $$ LANGUAGE plpgsql;
                """
        QueryDB.executeSqlCmd(sqlCmd=sqlCmd, params=None)
        logging.info(f"createTriggerFunction_InsertProject successfully.")

    except Exception:
        traceback.print_exc()
        logging.error(f"createTriggerFunction_InsertProject failed.")

def createTrigger_InsertProject():
    try:
        sqlCmd = f"""
                CREATE OR REPLACE TRIGGER trg_insert_projects_data
                AFTER INSERT ON projects
                FOR EACH ROW
                EXECUTE FUNCTION create_customer_partition_tables();
                """
        QueryDB.executeSqlCmd(sqlCmd=sqlCmd, params=None)
        logging.info(f"createTrigger_InsertProject successfully.")

    except Exception:
        traceback.print_exc()
        logging.error(f"createTrigger_InsertProject failed.")

"""
Create Trigger Functions:   set_testplan_version()
Create Tigger BEFORE INSERT testplans:    trg_insert_testplans_data --> set_testplan_version()
"""
def createTirggerFunction_InsertTestPlan():
    try:
        sqlCmd = f"""
                CREATE OR REPLACE FUNCTION set_testplan_version()
                RETURNS TRIGGER AS $$
                DECLARE
                    v_max_version INT;
                    v_num INT;
                BEGIN
                    -- 找出相同 testplan_name 的最大版本
                    SELECT MAX(version) 
                    INTO v_num
                    FROM testplans
                    WHERE testplan_name = NEW.testplan_name;

                    IF v_num IS NULL THEN
                        NEW.version := 1;
                    ELSE
                        NEW.version := (v_num + 1);
                    END IF;

                    RETURN NEW;
                END;
                $$ LANGUAGE plpgsql;
                """
        QueryDB.executeSqlCmd(sqlCmd=sqlCmd, params=None)
        logging.info(f"createTirggerFunction_InsertTestPlan successfully.")
    except Exception:
        traceback.print_exc()
        logging.error(f"createTirggerFunction_InsertTestPlan failed.")

def createTrigger_InsertTestPlan():
    try:
        sqlCmd = f"""
                CREATE OR REPLACE TRIGGER trg_insert_testplans_data
                BEFORE INSERT ON testplans
                FOR EACH ROW
                EXECUTE FUNCTION set_testplan_version();
                """
        QueryDB.executeSqlCmd(sqlCmd=sqlCmd, params=None)
        logging.info(f"createTrigger_InsertTestPlan successfully.")

    except Exception:
        traceback.print_exc()
        logging.error(f"createTrigger_InsertTestPlan failed.")

"""
Create temp_testplan_mapping table.
"""
def createTempTPNameMappingTable():
    try:
        sqlCmd = """
                CREATE TABLE IF not EXISTS temp_tpname_mapping (
                    filename TEXT NOT NULL,
                    ori_filename TEXT NOT NULL
                )
                """
        QueryDB.executeSqlCmd(sqlCmd=sqlCmd, params=None)
        logging.info("createTempTPNameMappingTable successfully.")

    except Exception:
        traceback.print_exc()
        logging.error("createTempTPNameMappingTable failed.")

