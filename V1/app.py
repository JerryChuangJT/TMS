from flask import Flask, jsonify
import traceback
import logging
import warnings
warnings.filterwarnings("ignore")

from routes.testplan import testplan_bp
import db.create_db as CreateDB


logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(name)s - %(message)s'
    # handlers=[
    #     logging.StreamHandler(),  # 輸出到終端
    #     logging.FileHandler('app.log', encoding='utf-8')  # 輸出到檔案
    # ]
)

### Create tables in the database.
### The tables need to be created in this order, 
### to make sure the foreign key references are valid.
CreateDB.createUserTable()
CreateDB.createProjectTable()
CreateDB.create_ProjectLeader_Table()
CreateDB.createTestPlanTable()
CreateDB.create_ProjectTestplan_Table()
CreateDB.createTicketTable()
CreateDB.create_TicketTestPlan_Table()

### Create partition base tables.
CreateDB.createTestPlanDataTable()
CreateDB.createTicketResulTable()

### Create trigger functions and triggers for partition tables
CreateDB.createTriggerFunction_InsertProject()
CreateDB.createTrigger_InsertProject()

### Create trigger functions and triggers for testplan versioning.
CreateDB.createTirggerFunction_InsertTestPlan()
CreateDB.createTrigger_InsertTestPlan()

# ### Create temp_testplan_mapping table.
# CreateDB.createTempTPNameMappingTable()



app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 100 * 1024 * 1024  
app.config['JSON_AS_ASCII'] = False

app.register_blueprint(testplan_bp)

@app.errorhandler(Exception)
def handle_exception(e):
    error_message = traceback.format_exc()
    response = {
        "message": str(error_message)
    }
    logging.error(f"Unhandled Exception: {error_message}")
    return jsonify(response), 500

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
    
