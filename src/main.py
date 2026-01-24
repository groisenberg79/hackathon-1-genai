import db
from db import run_select_one

print("db module file:", db.__file__)
print("SELECT 1 =>", run_select_one("SELECT 1;"))
print("db/user =>", run_select_one("SELECT current_database(), current_user;"))