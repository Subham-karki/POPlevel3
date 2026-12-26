"""
Lab Sample and Test Management System
Roles : Admin, Technician, Doctor, Patient
Data  : users.csv, samples.csv, tests.csv (created automatically)
Log   : activity_log.txt (every login, change and error is written here)
Needs : pip install pandas numpy matplotlib
"""

import os
import secrets
from abc import ABC, abstractmethod
from datetime import datetime
import hashlib

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

""" Constants """
LOG_FILE = "activity_log.txt"
ROLES = ("Admin", "Technician", "Doctor", "Patient")
STATUSES = ("Pending", "Completed", "Approved")
VISIBLE_TO_PATIENT = ("Approved",)
#This is to make sure that patients can only see the test's results that are approved.

TESTS = {
    "Vitals" : "Blood Pressure",
    "Blood" : "Blood Sugar (Fasting)",
    "Urine" : "Urine Sugar",
}
#The type of test that can be performed on the sample.

SAMPLE_TYPES = tuple(TESTS) #tuples so that they cannot be changed later on.

#Advice dictionary contains the advice to be given based on the test results that can be viewed by patients with their reports.
ADVICE = {
    "Normal Blood Pressure" : [
        "Your blood pressure is normal. Maintain a healthy lifestyle.",
        "Continue regular check-ups and monitor your blood pressure periodically.",
        "Maintain a balanced diet, exercise regularly, and manage stress levels."
        ],
    "Slightly High Blood Pressure": [
        "Cut down on salt and packaged or salty foods.",
        "Walk or exercise about 30 minutes most days.",
        "Keep a healthy weight and reduce stress.",
        "Recheck your blood pressure in a few weeks.",
    ],
    "High Blood Pressure (Hypertension)" : [
        "Your blood pressure is elevated. Consider lifestyle modifications and consult a healthcare professional.",
        "Reduce sodium intake, engage in regular physical activity, and manage stress.",
        "Avoid smoking and limit alcohol.",
        "Take any medicine exactly as your doctor prescribes.",
        ],
    "Low Blood Pressure (Hypotension)": [
        "Drink enough water through the day.",
        "Stand up slowly after sitting or lying down.",
        "Eat regular meals, not long gaps without food.",
        "See a doctor if you feel dizzy, faint or weak.",
        ],
    "Normal Blood Sugar" : [
        "Your blood sugar level is normal. Maintain a healthy lifestyle.",
        "Continue regular check-ups and monitor your blood sugar periodically.",
        "Maintain a balanced diet, exercise regularly, and manage stress levels."
        ],
    "Possible Prediabetes": [
        "Cut down on sugary drinks, sweets and white rice or bread.",
        "Walk or exercise at least 30 minutes most days.",
        "Losing a little weight can bring your sugar back to normal.",
        "Ask your doctor about a repeat or HbA1c test.",
    ],
    "Possible Diabetes": [
        "See your doctor soon for a confirmation test.",
        "Avoid sugary drinks and sweets; eat more vegetables and fibre.",
        "Exercise regularly and keep a healthy weight.",
        "Follow your doctor's advice on diet and medicine.",
    ],
    "Low Blood Sugar (Hypoglycemia)": [
        "If you feel shaky or sweaty, take something sugary right away.",
        "Do not skip meals.",
        "Talk to your doctor to find out why it is low.",
        "Get urgent help if you feel confused or faint.",
    ],
    "Normal Urine Sugar": [
        "No action needed. Keep a healthy lifestyle.",
    ],
    "Sugar in Urine (Glucosuria), check for Diabetes": [
        "See your doctor for a blood sugar test.",
        "Cut down on sugary food and drinks until then.",
        "Drink enough water.",
    ],
}
DEFAULT_ADVICE = ["Please consult your doctor for further evaluation and guidance."]

#FILES dictionary contains the names of the files and their respective columns to be created in future if they do not exist.
FILES = {
    "users.csv" : ["username", "password", "role", "full_name", "phone"],
    "samples.csv" : ["sample_id", "patient", "type", "date"],
    "tests.csv" : ["test_id", "sample_id", "name", "result", "value", "condition", "status"]
}
class LabError(Exception):
    """Error shown to the user and logged in the activity log file."""
    pass

def write_log(user, action):
    """Add one line to the log file."""
    stamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as file:
            file.write(f"{stamp} | {user} | {action}\n")
    except OSError:
        print("Warning: could not write to the log file.")

"""-------------File Handling Functions-------------"""
def load(name):
    try:
         return pd.read_csv(name, dtype=str, keep_default_na=False) #reads the  csv file and its content as string and fills the empty cells with empty string and "None" text stays the same.
    except (OSError, pd.errors.ParserError) as error:   #Oserror is raised when we cannot access the file/ ParserError is raised when the file is not in the correct format.
        raise LabError(f"Cannot read {name}: {error}")
    
def save(df, name):
    try:
        df.to_csv(name, index=False) #saves the dataframe to the csv file without the index column.
    except OSError as error:
        raise LabError(f"Cannot write {name}: {error}")
    
def setup_files():
    for name, columns in FILES.items():
        if not os.path.exists(name):  # checks if the file exists or not.
            save(pd.DataFrame(columns=columns), name)  # creates a new dataframe with the specified columns and saves it to the file.
        elif list(load(name).columns) != columns:  # checks if the columns in the file match the expected columns.
            raise SystemExit(f"{name} has old format. Please delete it and restart the program.")

    if load("users.csv").empty:  # runs once, after the loop, only if there are no users.
        first = pd.DataFrame(
            [["admin", "1234", "Admin", "", ""],
             ["tech", "1234", "Technician", "", ""],
             ["doctor", "1234", "Doctor", "", ""],
             ["P1", "1234", "Patient", "Sample Patient", "9800000000"]],
            columns=FILES["users.csv"])
        save(first, "users.csv")  # inside the if, so `first` always exists here.
    #password hashing of all the password in plain text
    users = load("users.csv")
    plain = ~users["password"].str.fullmatch(r"[0-9a-f]{32}\$[0-9a-f]{64}")
    if plain.any():
        users.loc[plain, "password"] = users.loc[plain, "password"].apply(hash_password)
        save(users, "users.csv")

def next_id(df, column, prefix): #prefix is the 1st letter of column name.
    """Return the next ID for a new row in a dataframe."""
    if df.empty:
        return f"{prefix}1" #it returns the first ID with the prefix if the dataframe is empty.
    else:
        numbers = df[column].str[len(prefix):].astype(int) #it extracts the numeric part of the ID by removing the prefix and converts it to integer.
        return f"{prefix}{numbers.max() + 1}" #it returns the next ID by finding the maximum number in the existing IDs and adding 1 to it, then concatenating it with the prefix.

def show(df):
    print("No records found." if df.empty else df.to_string(index=False)) #it prints the dataframe without the index column if it is not empty, otherwise it prints "No records found."

def find_user(users, text):
    match = users[
        users["username"].str.lower() == text.strip().lower()  #it search the user in the dataframe by comparing the lowercase version of the username with lowercase version of input text.
    ]  #.strip() is used to remove space from the input text. And it stores the matching rows in the match variable.
    if match.empty:
        return None #if there is no match, it returns None.
    else:
        return match.iloc[0] #if there is a match, it returns the first row of the match dataframe i.e matching user details stored in match variable.

def hash_password(password, salt=None):
    """Return 'salt$hash' for a password."""
    if salt is None:
        salt = secrets.token_hex(16)  # new random salt
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 600_000)
    return f"{salt}${digest.hex()}"

def check_password(password, stored):
    """True if the typed password matches the stored hash."""
    salt = stored.split("$")[0]
    return secrets.compare_digest(hash_password(password, salt), stored)

def phone_taken(phone):
    """True if any account already uses this phone number."""
    return phone in set(load("users.csv")["phone"])


def create_patient(full_name, phone, password=None):
    """Make a patient account with an automatic ID (P1, P2, ...)."""
    users = load("users.csv")
    if phone in set(users["phone"]):
        raise LabError("An account with this phone number already exists.")
    ids = users[users["username"].str.fullmatch(r"[Pp]\d+")] 
    patient_id = next_id(ids, "username", "P") #this creates a new patient id by calling next_id function.
    if password is None:
        password = str(secrets.randbelow(9000) + 1000)   # This creates a random 4-digit password for the patient if no password is provided.
    users.loc[len(users)] = [patient_id, hash_password(password), "Patient", full_name, phone]
    save(users, "users.csv")
    return patient_id, password

"""-------------Input Handling Functions-------------"""
def ask(prompt):
    while True:
        value = input(prompt).strip() #it ask the user for input and removes any leading or trailing whitespace from the input.
        if value:
            return value
        print("This field cannot be empty.")

#Choose function displays a list of options to the user and prompts them to select one by entering the corresponding number. It validates the input and returns the selected option.
def choose(prompt, options):
    for index, option in enumerate(options, 1): #index starts from 1 instead of 0.
        print(f"  {index}. {option}") 
    while True:
        try:
            index = int(input(prompt))
            if 1 <= index <= len(options): #it checks if the entered index is within the valid range of options.
                return options[index - 1] 
        except ValueError:
            pass
        print("Invalid choice.")

def number(prompt):
    while True:
        try:
            value = float(input(prompt)) #it prompts the user to enter a number and converts the input to a float.
            if 0 <= value < 500: #it checks if the entered value is within the valid range of 0 to 500.
                return value
        except ValueError:
            pass
        print("Enter a valid number.")

def ask_phone(): #this function prompts the user to enter a phone number.
    while True:
        phone = ask("Phone number: ")
        if phone.isdigit() and 7 <= len(phone) <= 15: #it checks if the entered phone number consists of only digits and has a length between 7 and 15 characters.
            return phone
        print("Enter digits only (7 to 15 digits).")

# ---------- Result checking (if / elif / else) ----------
def check_result(test_name):
    """Technician types the readings. Returns (result text, main value, condition)."""
    if test_name == "Blood Pressure":
        while True:
            upper = number("Systolic (upper): ")
            lower = number("Diastolic (lower): ")
            if lower < upper:
                break  # readings make sense, leave the loop
            print("Diastolic must be lower than systolic. Enter both again.")

        if upper >= 140 or lower >= 90:
            condition = "High Blood Pressure (Hypertension)"
        elif upper < 90 or lower < 60:
            condition = "Low Blood Pressure (Hypotension)"
        elif upper >= 120 or lower >= 80:
            condition = "Slightly High Blood Pressure"
        else:
            condition = "Normal Blood Pressure"
        return f"{upper:g}/{lower:g} mmHg", upper, condition
    
    level = number("Sugar level (mg/dL): ")
    if test_name == "Blood Sugar (Fasting)":
        if level < 70:
            condition = "Low Blood Sugar (Hypoglycemia)"
        elif level < 100:
            condition = "Normal Blood Sugar"
        elif level < 126:
            condition = "Possible Prediabetes"
        else:
            condition = "Possible Diabetes"

    else:  # Urine Sugar
        if level <= 15:
            condition = "Normal Urine Sugar"
        else:
            condition = "Sugar in Urine (Glucosuria), check for Diabetes"
    return f"{level:g} mg/dL", level, condition

class User(ABC):
    def __init__(self, username, full_name=""):
        self._username = username           # protected (encapsulation)
        self._full_name = full_name
        
    @property
    def username(self):
        return self._username

    @abstractmethod
    def menu(self):
        """Return a dictionary: option -> (label, method)."""

    @abstractmethod
    def show_menu(self):
        """Print this role's dashboard box."""

    def dashboard(self):
        write_log(self._username, f"Logged in as {type(self).__name__}") #this logs the login activity of the user with their username and role in the activity log file.
        while True:
            actions = self.menu()
            self.show_menu()
            choice = input("    *Enter your choice ===>    ").strip() 
            if choice == "0":
                print("\n   Logging out...\n")
                write_log(self._username, "Logged out")
                return
            try: #exception handling is used to catch any LabError that may occur during the execution of the selected action.
                if choice not in actions:
                    raise LabError("Invalid choice.")
                actions[choice][1]()
            except LabError as error:
                print("Error:", error)
                write_log(self._username, f"Error: {error}")

    def change_password(self):
        users = load("users.csv")
        new = hash_password(ask("New password: "))
        users.loc[users["username"] == self._username, "password"] = new #it updates the password by locating the row in the users.csv file that matches the current user's username and assigning the new password to the "password" column of that row.
        save(users, "users.csv")
        write_log(self._username, "Changed own password")
        print("Password changed.")

    def view_samples(self):
        show(load("samples.csv")) #it loads the samples.csv file and displays its contents using the show function.

    def view_tests(self):
        show(load("tests.csv")) #it loads the tests.csv file and displays its contents using the show function.
"""ADMIN SECTION"""
class Admin(User):
    def show_menu(self):
        print(f"\n   Welcome, {self._full_name or self._username}! (ID: {self._username})")
        print("  +================================================+")
        print("  |                                                |")
        print("  |          [ MEDICAL LABORATORY ]                |")
        print("  |                                                |")
        print("  |       +----------------------------+           |")
        print("  |       |       ADMIN PANEL          |           |")
        print("  |       +----------------------------+           |")
        print("  |                                                |")
        print("  +------------------------------------------------+")
        print("  |                                                |")
        print("  |  [1] Add user                                  |")
        print("  |  [2] View users                                |")
        print("  |  [3] Reset user password                       |")
        print("  |  [4] Delete user                               |")
        print("  |                                                |")
        print("  +------------------------------------------------+")
        print("  |                                                |")
        print("  |  [5] View samples                              |")
        print("  |  [6] View tests                                |")
        print("  |  [7] Delete sample                             |")
        print("  |                                                |")
        print("  +------------------------------------------------+")
        print("  |                                                |")
        print("  |  [8] Insights (charts)                         |")
        print("  |  [9] View activity log                         |")
        print("  |                                                |")
        print("  +------------------------------------------------+")
        print("  |                                                |")
        print("  |  [0] Logout                                    |")
        print("  |                                                |")
        print("  +================================================+")

    def menu(self):
        return {
            "1": ("Add user", self.add_user),
            "2": ("View users", self.view_users),
            "3": ("Reset user password", self.reset_password),
            "4": ("Delete user", self.delete_user),
            "5": ("View samples", self.view_samples),
            "6": ("View tests", self.view_tests),
            "7": ("Delete sample", self.delete_sample),
            "8": ("Insights (charts)", self.insights),
            "9": ("View activity log", self.view_log),
        }
    """CRUDE FUNCTIONS"""
    def add_user(self):
        users = load("users.csv")
        role = choose("Role: ", ROLES)
        if role == "Patient":
            patient_id, password = create_patient(ask("Full name: "), ask_phone())
            write_log(self._username, f"Added patient {patient_id}")
            print(f"Patient created. ID: {patient_id}   Temporary password: {password}")
            return
        username = ask("Username: ").lower() #this makes username input lowercase
        if find_user(users, username) is not None:
            raise LabError("Username already exists.")
        users.loc[len(users)] = [username, hash_password(ask("Password: ")), role, "", ""]
        save(users, "users.csv")
        write_log(self._username, f"Added user {username}")
        print("User added.")

    def view_users(self):
        show(load("users.csv")[["username", "role", "full_name", "phone"]])

    def reset_password(self):
        users = load("users.csv")
        row = find_user(users, ask("Username or Patient ID: "))
        if row is None:
            raise LabError("User not found.")
        users.loc[users["username"] == row["username"], "password"] = hash_password(ask("New password: "))
        save(users, "users.csv")
        write_log(self._username, f"Reset password of {row['username']}")
        print("Password reset.")

    def delete_user(self):
        users = load("users.csv")
        row = find_user(users, ask("Username or Patient ID: "))
        if row is None:
            raise LabError("User not found.")
        if row["username"] == self._username:
            raise LabError("You cannot delete yourself.")
        if row["role"] == "Patient":
            samples, tests = load("samples.csv"), load("tests.csv")
            ids = samples.loc[samples["patient"] == row["username"], "sample_id"]
            save(tests[~tests["sample_id"].isin(ids)], "tests.csv")
            save(samples[samples["patient"] != row["username"]], "samples.csv")
        save(users[users["username"] != row["username"]], "users.csv") #saves the users.csv after deleting the user.
        write_log(self._username, f"Deleted user {row['username']}")
        print("User deleted.")

    def delete_sample(self):
        samples, tests = load("samples.csv"), load("tests.csv")
        sample_id = ask("Sample ID: ").upper()
        if sample_id not in set(samples["sample_id"]):
            raise LabError("Sample not found.")
        save(samples[samples["sample_id"] != sample_id], "samples.csv") #this removes the searched sample id row.
        save(tests[tests["sample_id"] != sample_id], "tests.csv")
        write_log(self._username, f"Deleted sample {sample_id} and its tests")
        print("Sample and its tests deleted.")
    """USE OF MATPLOTLIB"""
    def insights(self):
        samples, tests = load("samples.csv"), load("tests.csv")
        print(f"\nSamples: {len(samples)}   Tests: {len(tests)}")
        done = tests[tests["status"] != "Pending"].copy()
        if done.empty:
            print("No finished tests yet, so there is nothing to chart.")
            return

        done["value"] = pd.to_numeric(done["value"])
        print("\nAverage reading per test (numpy):")
        for name in sorted(set(done["name"])):
            values = done.loc[done["name"] == name, "value"].to_numpy()
            print(f"  {name}: mean {np.mean(values):.1f}, "
                  f"min {np.min(values):g}, max {np.max(values):g}")

        fig, (left, right) = plt.subplots(1, 2, figsize=(12, 5))
        counts = done["condition"].value_counts()
        left.barh(counts.index, counts.to_numpy(), color="skyblue")
        left.set_title("Patients by condition")
        left.set_xlabel("Number of tests")
        left.xaxis.get_major_locator().set_params(integer=True)

        status = tests["status"].value_counts()
        right.pie(status.to_numpy(), labels=status.index, autopct="%1.0f%%")
        right.set_title("Test status")
        plt.tight_layout()
        plt.show()
        write_log(self._username, "Viewed insights")

    def view_log(self):
        if not os.path.isfile(LOG_FILE):
            print("The log is empty.")
            return
        with open(LOG_FILE, encoding="utf-8") as file:
            for line in file.readlines()[-20:]:             # last 20 lines
                print(line.rstrip())
"""TECHNICIAN SECTION"""
class Technician(User):
    def show_menu(self):
        print(f"\n   Welcome, {self._full_name or self._username}! (ID: {self._username})")
        print()
        print("  +==================================================+")
        print("  |                                                  |")
        print("  |          MEDICAL DIAGNOSTICS DIVISION            |")
        print("  |                                                  |")
        print("  |       +--------------------------------+         |")
        print("  |       |    T E C H N I C I A N         |         |")
        print("  |       |       WORKSTATION              |         |")
        print("  |       +--------------------------------+         |")
        print("  |                                                  |")
        print("  |  .--------------------------------------------.  |")
        print("  |  |          PATIENT & SPECIMEN                |  |")
        print("  |  |                                            |  |")
        print("  |  |   (1) Register new patient                 |  |")
        print("  |  |   (2) Register sample                      |  |")
        print("  |  |   (3) View samples                         |  |")
        print("  |  |                                            |  |")
        print("  |  +--------------------------------------------+  |")
        print("  |  |          LABORATORY TESTING                |  |")
        print("  |  |                                            |  |")
        print("  |  |   (4) Assign test                          |  |")
        print("  |  |   (5) Enter/edit result                    |  |")
        print("  |  |   (6) View tests                           |  |")
        print("  |  |   (7) Results ready to call                |  |")
        print("  |  |                                            |  |")
        print("  |  '--------------------------------------------'  |")
        print("  |                                                  |")
        print("  |  +--------------------------------------------+  |")
        print("  |  |   (8) Change my password                   |  |")
        print("  |  |   (0) Logout                               |  |")
        print("  |  +--------------------------------------------+  |")
        print("  |                                                  |")
        print("  +==================================================+")
        print()

    def menu(self):
        return {
            "1": ("Register new patient", self.new_patient),
            "2": ("Register sample", self.add_sample),
            "3": ("View samples", self.view_samples),
            "4": ("Assign test", self.add_test),
            "5": ("Enter/edit result", self.enter_result),
            "6": ("View tests", self.view_tests),
            "7": ("Results ready to call", self.ready_results),
            "8": ("Change my password", self.change_password),
        }  

    def new_patient(self):
        patient_id, password = create_patient(ask("Full name: "), ask_phone()) #it ask the patient's full name and no.
        write_log(self._username, f"Registered patient {patient_id}")
        print("\n--- Give this to the patient ---")
        print(f"Patient ID        : {patient_id}")
        print(f"Temporary password: {password}")
        print("Ask them to change the password after the first login.")

    def add_sample(self):
        users, samples = load("users.csv"), load("samples.csv")
        row = find_user(users, ask("Patient ID (for example P1): "))
        if row is None or row["role"] != "Patient":   #if row with patientid isnot found it creates a laberror.
            raise LabError("No patient with that ID. Register the patient first.")
        print(f"Patient: {row['full_name']}  (phone {row['phone']})")
        if input("Is this the right patient? (yes/no): ").strip().lower() != "yes": #It is to verify whether the patient id belongs to the required patient
            print("Cancelled.")
            return
        sample_id = next_id(samples, "sample_id", "S")
        samples.loc[len(samples)] = [sample_id, row["username"],
                                     choose("Sample type: ", SAMPLE_TYPES),
                                     datetime.now().strftime("%Y-%m-%d")] #it creates a new row of sample in samples.csv
        save(samples, "samples.csv")
        write_log(self._username,
                  f"Registered sample {sample_id} for {row['username']}")
        print(f"Registered. Sample ID: {sample_id}  Patient ID: {row['username']}")
        print("Give both IDs to the patient on a receipt.")

    def add_test(self):
        samples, tests = load("samples.csv"), load("tests.csv")
        sample_id = ask("Sample ID: ").upper()
        row = samples[samples["sample_id"] == sample_id]
        if row.empty:
            raise LabError("Sample not found.")
        name = TESTS[row["type"].iloc[0]]
        if not tests[(tests["sample_id"] == sample_id)
                     & (tests["name"] == name)].empty:
            raise LabError("This test is already assigned to the sample.")
        test_id = next_id(tests, "test_id", "T")
        tests.loc[len(tests)] = [test_id, sample_id, name, "", "", "", "Pending"]
        save(tests, "tests.csv")
        write_log(self._username, f"Assigned {name} ({test_id}) to {sample_id}")
        print(f"{name} assigned with ID {test_id}")

    def enter_result(self):
        tests = load("tests.csv")
        test_id = ask("Test ID: ").upper()
        mask = tests["test_id"] == test_id
        if not mask.any():
            raise LabError("Test not found.")
        if tests.loc[mask, "status"].iloc[0] == "Approved": #if test id is found the status becomes Approved.
            raise LabError("An approved result cannot be changed.")
        result, value, condition = check_result(tests.loc[mask, "name"].iloc[0])
        tests.loc[mask, ["result", "value", "condition", "status"]] = [
            result, f"{value:g}", condition, "Completed"]
        save(tests, "tests.csv")
        write_log(self._username, f"Entered result for {test_id}: {result}")
        print(f"Result saved: {result}")
        print(f"Condition   : {condition}")

    def ready_results(self):
        users, samples, tests = (load("users.csv"), load("samples.csv"),
                                 load("tests.csv"))
        ready = tests[tests["status"].isin(VISIBLE_TO_PATIENT)] #ready stores the dataframe of patient whose status is APPROVED.
        table = (ready.merge(samples[["sample_id", "patient"]], on="sample_id")
                      .merge(users[["username", "full_name", "phone"]],
                             left_on="patient", right_on="username")) #this merges ready dataframe tables with requied informations from csv files.
        print("Call these patients: their results are ready.")
        show(table[["test_id", "name", "patient", "full_name", "phone"]])

"""DOCTOR SECTION"""
class Doctor(User):
    def show_menu(self):
        print(f"\n   Welcome, {self._full_name or self._username}! (ID: {self._username})")
        print()
        print("  +==================================================+")
        print("  |                                                  |")
        print("  |              [ CLINICAL DIVISION ]               |")
        print("  |                                                  |")
        print("  |        +------------------------------+          |")
        print("  |        |       D O C T O R            |          |")
        print("  |        |       CONTROL PANEL          |          |")
        print("  |        +------------------------------+          |")
        print("  |                                                  |")
        print("  |  .--------------------------------------------.  |")
        print("  |  |                                            |  |")
        print("  |  |   (1) View samples                         |  |")
        print("  |  |                                            |  |")
        print("  |  |   (2) View tests                           |  |")
        print("  |  |                                            |  |")
        print("  |  |   (3) Approve result                       |  |")
        print("  |  |                                            |  |")
        print("  |  |   (4) Search patient report                |  |")
        print("  |  |                                            |  |")
        print("  |  |   (5) Change my password                   |  |")
        print("  |  |                                            |  |")
        print("  |  '--------------------------------------------'  |")
        print("  |                                                  |")
        print("  |  +--------------------------------------------+  |")
        print("  |  |              (0) Logout                    |  |")
        print("  |  +--------------------------------------------+  |")
        print("  |                                                  |")
        print("  +==================================================+")
        print()

    def menu(self):
        return {
            "1": ("View samples", self.view_samples),
            "2": ("View tests", self.view_tests),
            "3": ("Approve result", self.approve),
            "4": ("Search patient report", self.patient_report),
            "5": ("Change my password", self.change_password),
        }

    def approve(self):
        tests = load("tests.csv")
        test_id = ask("Test ID: ").upper()
        mask = tests["test_id"] == test_id  #search the test id and stores it
        if not mask.any():
            raise LabError("Test not found.\n")
        status = tests.loc[mask, "status"].iloc[0]
        if status == "Approved":
            raise LabError("Already approved.\n")
        if tests.loc[mask, "status"].iloc[0] != "Completed":
            raise LabError("Only completed tests can be approved.\n")
        tests.loc[mask, "status"] = "Approved"
        save(tests, "tests.csv")
        write_log(self._username, f"Approved {test_id}") #log writing.
        print("Result approved. \n")

    def patient_report(self):
        users, samples, tests = (load("users.csv"), load("samples.csv"),
                                 load("tests.csv"))
        row = find_user(users, ask("Patient ID: "))
        if row is None or row["role"] != "Patient":
            raise LabError("Patient not found.")
        print(f"Patient: {row['full_name']}  (phone {row['phone']})")
        ids = samples.loc[samples["patient"] == row["username"], "sample_id"]
        show(tests[tests["sample_id"].isin(ids)])

"""PATIENT SECTION"""
class Patient(User):
    def show_menu(self):
        print(f"\n   Welcome, {self._full_name or self._username}! (ID: {self._username})")
        print()
        print("  .================================================.")
        print("  |                                                |")
        print("  |             MEDICAL RECORDS UNIT               |")
        print("  |                                                |")
        print("  |       +--------------------------------+       |")
        print("  |       |       PATIENT DASHBOARD        |       |")
        print("  |       +--------------------------------+       |")
        print("  |                                                |")
        print("  |   .----------------------------------------.   |")
        print("  |   |                                        |   |")
        print("  |   |    (1) My test results                 |   |")
        print("  |   |                                        |   |")
        print("  |   |    (2) My samples                      |   |")
        print("  |   |                                        |   |")
        print("  |   |    (3) Change my password              |   |")
        print("  |   |                                        |   |")
        print("  |   '----------------------------------------'   |")
        print("  |                                                |")
        print("  |   +----------------------------------------+   |")
        print("  |   |    (0) Logout                          |   |")
        print("  |   +----------------------------------------+   |")
        print("  |                                                |")
        print("  '================================================'")
        print()

    def menu(self):
        return {
            "1": ("My test results", self.my_results),
            "2": ("My samples", self.my_samples),
            "3": ("Change my password", self.change_password),
        }

    def _my_sample_ids(self):
        samples = load("samples.csv") #it loads the samples.csv file
        return samples.loc[samples["patient"] == self._username, "sample_id"] #it locates the sample id and display it.

    def my_samples(self):
        samples = load("samples.csv")
        show(samples[samples["patient"] == self._username])#it displays sample's information

    def my_results(self):
        tests = load("tests.csv")
        mine = tests[tests["sample_id"].isin(self._my_sample_ids())] #.isin() checks whether each sample ID in the tests DataFrame exists in the patient's sample ID collection.
        if mine.empty:
            print("You have no tests yet.")
            return
        for _, test in mine.iterrows():
            print(f"\nTest {test['test_id']}: {test['name']} "
                  f"(sample {test['sample_id']})")
            if test["status"] in VISIBLE_TO_PATIENT:
                print(f"  Result   : {test['result']}")
                print(f"  Condition: {test['condition']} \n")
                print("  What you can do:")
                for tip in ADVICE.get(test["condition"], DEFAULT_ADVICE):
                    print(f"    - {tip}\n")
                print("  This is general advice. Talk to your doctor.")
            else:
                print("  Your test is still under work. Please check again later.\n")
        write_log(self._username, "Viewed own results")

"""----MAIN PROGRAM----"""
CLASSES = {"Admin": Admin, "Technician": Technician,
           "Doctor": Doctor, "Patient": Patient} #creates a dictionary and assign roles to their respective classes.

def login():
    users = load("users.csv")
    for left in (2, 1, 0): #this creates 3 attempts for password
        username = ask("Username or Patient ID: ")
        password = ask("Password: ")
        row = find_user(users, username)
        if row is not None and check_password(password, row["password"]):
            write_log(username, "Login Success")
            return CLASSES[row["role"]](row["username"], row["full_name"])
        write_log(username, "Failed login")
        print(f"Invalid login. {left} attempts remaining.")
    return None

def register_patient():
    """A patient creates their own account."""
    name, phone = ask("Full name: "), ask_phone() #ask the info and stores it in the variable
    if phone_taken(phone):
        raise LabError("An account with this phone number already exists. "
                       "Log in with your Patient ID instead.")
    patient_id, _ = create_patient(name, phone, ask("Choose a password: "))
    write_log(patient_id, "Patient account created")
    print(f"Account created. Your Patient ID is {patient_id}. Use it to log in.")

def track_sample():
    """No login needed. Shows only whether the result is ready."""
    samples, tests = load("samples.csv"), load("tests.csv")
    sample_id = ask("Sample ID (from your receipt): ").upper()
    patient_id = ask("Patient ID: ").upper()
    found = samples[(samples["sample_id"] == sample_id)
                    & (samples["patient"] == patient_id)] #checks whether sampleid and test id exist
    if found.empty:
        print("No sample found. Check both IDs on your receipt.")
        return
    mine = tests[tests["sample_id"] == sample_id]
    write_log(patient_id, f"Tracked sample {sample_id}")
    if not mine.empty and mine["status"].isin(VISIBLE_TO_PATIENT).all(): #checks whether status of the test of patient is APPROVED 
        print("Your result is READY. Log in with your Patient ID to see it.")
    else:
        print("Your test is still under work. Please check again later.")

def main():
    setup_files()
    while True:
        print()
        print("  +==================================================+")
        print("  |                                                  |")
        print("  |             MEDICAL LABORATORY SYSTEM            |")
        print("  |                 PATIENT SERVICES                 |")
        print("  |                                                  |")
        print("  +==================================================+")
        print("  |                                                  |")
        print("  |             [ LAB ACCESS TERMINAL ]              |")
        print("  |                                                  |")
        print("  |   +------------------------------------------+   |")
        print("  |   |                                          |   |")
        print("  |   |   [1] Login                              |   |")
        print("  |   |                                          |   |")
        print("  |   |   [2] Patient sign up                    |   |")
        print("  |   |                                          |   |")
        print("  |   |   [3] Track my sample (no login)         |   |")
        print("  |   |                                          |   |")
        print("  |   |   [4] Exit                               |   |")
        print("  |   |                                          |   |")
        print("  |   +------------------------------------------+   |")
        print("  |                                                  |")
        print("  +==================================================+")
        print()
        choice = input("Choice: ").strip()
        try:
            if choice == "1":
                user = login()
                if user:
                    user.dashboard()
            elif choice == "2":
                register_patient()
            elif choice == "3":
                track_sample()
            elif choice == "4":
                print("Bye!")
                break
            else:
                print("Invalid choice.")
        except LabError as error:
            print("Error:", error)


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\nGoodbye.")
