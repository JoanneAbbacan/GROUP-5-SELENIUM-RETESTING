import os
import csv
import time
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (
    TimeoutException,
    StaleElementReferenceException,
    ElementClickInterceptedException
)

# ==========================================
# TC-LGN-02: EMPTY REQUIRED FIELDS
# ==========================================

# TEST ACCOUNT CREDENTIALS
EMAIL = 'jbabbacan@gmail.com'
PASSWORD = os.getenv('TC_LGN_PASSWORD', 'ABCabc1234!')
URL = 'https://sortrleaddistribution-client.onrender.com/'

# ==========================================
# TIMEOUT SETTINGS
# ==========================================

TIMEOUT = 120

# ==========================================
# EVIDENCE FOLDER
# ==========================================

RUN_ID = datetime.now().strftime('%Y%m%d_%H%M%S')
FOLDER = os.path.join('TC-LGN-02_Evidence', RUN_ID)
os.makedirs(FOLDER, exist_ok=True)

# ==========================================
# ELEMENT LOCATORS
# ==========================================

ADD_LEAD = (By.XPATH, "//*[normalize-space()='Add New Lead']")
LEADS_LIST = (By.XPATH, "//li[contains(@class,'ps-menuitem-root')][.//*[normalize-space()='Leads']]")
SUBMIT = (By.CSS_SELECTOR, 'button[type="submit"]')
SUCCESS = (By.XPATH, "//*[normalize-space()='New lead added!']")
TYPE = (By.CSS_SELECTOR, '[role="combobox"]')
BACKDROP = (By.CSS_SELECTOR, '.MuiBackdrop-root')

# ==========================================
# REQUIRED FIELDS AND TEST SCENARIOS
# ==========================================

FIELDS = {
    'name': 'Lead_Name',
    'phonenumber': 'Phone_Number',
    'streetaddress': 'Street_Address',
    'city': 'City',
    'postcode': 'Postcode',
    'emailaddress': 'Email_Address'
}
SCENARIOS = ['type', *FIELDS, 'all']

# ==========================================
# CONFIGURE CHROME
# ==========================================

options = webdriver.ChromeOptions()
options.add_argument('--start-maximized')
options.add_argument('--force-device-scale-factor=0.8')
driver = webdriver.Chrome(options=options)
driver.set_page_load_timeout(TIMEOUT)

# ==========================================
# TEST RESULT STORAGE
# ==========================================

results = []
deadline = 0


# Start scenario timer

def start_timer():
    global deadline
    deadline = time.monotonic() + TIMEOUT


# Check remaining wait time

def remaining_wait():
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        raise TimeoutException('120-second time limit exceeded')
    return WebDriverWait(
        driver,
        remaining,
        poll_frequency=0.2,
        ignored_exceptions=(StaleElementReferenceException,)
    )


# Check element visibility

def visible(locator):
    return any(e.is_displayed() for e in driver.find_elements(*locator))


# Locate input field

def field(key):
    return remaining_wait().until(EC.visibility_of_element_located((By.NAME,key)))


# Enter or clear input

def enter(element, value):
    element.click()
    element.send_keys(Keys.CONTROL, 'a')
    element.send_keys(Keys.BACKSPACE)
    if value:
        element.send_keys(value)


# Save screenshot

def shot(name):
    path = os.path.join(FOLDER, name + '.png')
    driver.save_screenshot(path)
    print('Screenshot:', path)


# Automatic login and navigation

def login():
    # ==========================================
    # STEP 1: OPEN THE APPLICATION
    # ==========================================

    driver.get(URL)
    print("Website opened.")

    # ==========================================
    # STEP 2: ENTER EMAIL
    # ==========================================

    email_field = remaining_wait().until(
        EC.visibility_of_element_located(
            (By.CSS_SELECTOR, 'input[type="email"]')
        )
    )
    email_field.send_keys(EMAIL)
    print("Email entered.")

    # ==========================================
    # STEP 3: ENTER PASSWORD
    # ==========================================

    password_field = remaining_wait().until(
        EC.visibility_of_element_located(
            (By.CSS_SELECTOR, 'input[type="password"]')
        )
    )
    password_field.send_keys(PASSWORD)
    print("Password entered.")

    # ==========================================
    # STEP 4: CLICK LOG IN
    # ==========================================

    login_button = remaining_wait().until(
        EC.element_to_be_clickable(
            (By.XPATH, "//button[normalize-space()='Log In']")
        )
    )
    login_button.click()
    print("Login button clicked.")

    # ==========================================
    # STEP 5: CONFIRM SUCCESSFUL LOGIN
    # ==========================================

    leads_link = remaining_wait().until(
        EC.element_to_be_clickable(LEADS_LIST)
    )
    print("Login successful.")

    # ==========================================
    # STEP 6: OPEN THE LEADS PAGE
    # ==========================================

    leads_link.click()
    remaining_wait().until(EC.element_to_be_clickable(ADD_LEAD))
    print("Leads page opened.")


# Open add new lead form

def open_form():
    remaining_wait().until(EC.invisibility_of_element_located(SUCCESS))
    remaining_wait().until(EC.invisibility_of_element_located(BACKDROP))
    remaining_wait().until(
        EC.element_to_be_clickable(ADD_LEAD)
    ).click()
    field('name')


# Keep the form open between scenarios.
# Reopen only if the application has closed it.

def ensure_form():
    remaining_wait().until(EC.invisibility_of_element_located(SUCCESS))
    if visible((By.CSS_SELECTOR, '[role="listbox"]')):
        driver.switch_to.active_element.send_keys(Keys.ESCAPE)
        remaining_wait().until(EC.invisibility_of_element_located((By.CSS_SELECTOR, '[role="listbox"]')))
    if visible((By.NAME, 'streetaddress')):
        print('Reusing the existing Add New Lead form.')
    else:
        open_form()
        print('Add New Lead form opened.')


# Verify empty type

def type_empty():
    dropdown = remaining_wait().until(EC.visibility_of_element_located(TYPE))
    value = dropdown.text.strip().lower().replace('*','').strip()
    return value in ('', 'type', 'select type', 'select', 'select lead type', 'choose one')


# Select hotel safely

def select_type(empty=False):
    dropdown = remaining_wait().until(EC.element_to_be_clickable(TYPE))
    # Open the Type dropdown.
    dropdown.click()
    locator = (By.XPATH, "//*[@role='option'][normalize-space()='Choose One' or @data-value='']") if empty else (By.CSS_SELECTOR, 'li[role="option"][data-value="Hotel"]')

    def click_hotel(browser):
        try:
            for option in browser.find_elements(*locator):
                if not option.is_displayed() or not option.is_enabled():
                    continue
                # Scroll Hotel into view before clicking.
                browser.execute_script("arguments[0].scrollIntoView({block:'center', inline:'nearest', behavior:'instant'});", option)
                # Verify that another option is not blocking Hotel.
                ready = browser.execute_script("""
                    const e = arguments[0], r = e.getBoundingClientRect();
                    const hit = document.elementFromPoint(r.left+r.width/2, r.top+r.height/2);
                    return !!hit && (hit === e || e.contains(hit));
                """, option)
                if ready:
                    option.click()
                    return True
        except (ElementClickInterceptedException, StaleElementReferenceException):
            return False
        return False

    # Retry intercepted clicks and verify the selected option.
    remaining_wait().until(click_hotel)
    remaining_wait().until(EC.invisibility_of_element_located((By.CSS_SELECTOR, '[role="listbox"]')))
    if empty:
        assert type_empty(), 'Type is not empty'
    else:
        remaining_wait().until(lambda d: any(e.is_displayed() and e.text.strip() == 'Hotel' for e in d.find_elements(*TYPE)))
    print('Type:', 'EMPTY' if empty else 'Hotel')


# Prepare and verify required fields

def prepare(target):
    # Locate the Type dropdown; select Hotel or leave it empty.
    type_field = remaining_wait().until(
        EC.visibility_of_element_located(TYPE)
    )
    if target in ("type", "all"):
        if not type_empty():
            select_type(empty=True)
        assert type_empty(), "Type is not empty"
    elif type_field.text.strip() != "Hotel":
        select_type()

    # Locate the Lead Name field; enter the name or leave it empty.
    lead_name_field = remaining_wait().until(
        EC.visibility_of_element_located(
            (By.NAME, "name")
        )
    )
    expected_value = "" if target in ("name", "all") else "Only Drans"
    current_value = lead_name_field.get_attribute("value") or ""
    if current_value != expected_value:
        enter(lead_name_field, expected_value)
        print("name: updated")
    if target in ("name", "all"):
        empty_lead_name_field = lead_name_field
        assert not empty_lead_name_field.get_attribute("value"), "Field is not empty"
    else:
        actual_value = lead_name_field.get_attribute("value") or ""
        assert actual_value == "Only Drans", "Input mismatch"

    # Locate the Phone Number field; enter the Australian number or leave it empty.
    phone_field = remaining_wait().until(
        EC.visibility_of_element_located(
            (By.NAME, "phonenumber")
        )
    )
    expected_value = "" if target in ("phonenumber", "all") else "0491570006"
    current_value = phone_field.get_attribute("value") or ""
    current_value = "".join(c for c in current_value if c.isdigit())
    if current_value != expected_value:
        enter(phone_field, expected_value)
        print("phonenumber: updated")
    if target in ("phonenumber", "all"):
        empty_phone_field = phone_field
        assert not empty_phone_field.get_attribute("value"), "Field is not empty"
    else:
        actual_value = phone_field.get_attribute("value") or ""
        actual_value = "".join(c for c in actual_value if c.isdigit())
        assert actual_value == "0491570006", "Input mismatch"

    # Locate the Street Address field; enter the address or leave it empty.
    street_address_field = remaining_wait().until(
        EC.visibility_of_element_located(
            (By.NAME, "streetaddress")
        )
    )
    expected_value = "" if target in ("streetaddress", "all") else "100 Test Street"
    current_value = street_address_field.get_attribute("value") or ""
    if current_value != expected_value:
        enter(street_address_field, expected_value)
        print("streetaddress: updated")
    if target in ("streetaddress", "all"):
        empty_street_address_field = street_address_field
        assert not empty_street_address_field.get_attribute("value"), "Field is not empty"
    else:
        actual_value = street_address_field.get_attribute("value") or ""
        assert actual_value == "100 Test Street", "Input mismatch"

    # Locate the City field; enter Sydney or leave it empty.
    city_field = remaining_wait().until(
        EC.visibility_of_element_located(
            (By.NAME, "city")
        )
    )
    expected_value = "" if target in ("city", "all") else "Sydney"
    current_value = city_field.get_attribute("value") or ""
    if current_value != expected_value:
        enter(city_field, expected_value)
        print("city: updated")
    if target in ("city", "all"):
        empty_city_field = city_field
        assert not empty_city_field.get_attribute("value"), "Field is not empty"
    else:
        actual_value = city_field.get_attribute("value") or ""
        assert actual_value == "Sydney", "Input mismatch"

    # Locate the Postcode field; enter 2000 or leave it empty.
    postcode_field = remaining_wait().until(
        EC.visibility_of_element_located(
            (By.NAME, "postcode")
        )
    )
    expected_value = "" if target in ("postcode", "all") else "2000"
    current_value = postcode_field.get_attribute("value") or ""
    if current_value != expected_value:
        enter(postcode_field, expected_value)
        print("postcode: updated")
    if target in ("postcode", "all"):
        empty_postcode_field = postcode_field
        assert not empty_postcode_field.get_attribute("value"), "Field is not empty"
    else:
        actual_value = postcode_field.get_attribute("value") or ""
        assert actual_value == "2000", "Input mismatch"

    # Locate the Email Address field; enter the email or leave it empty.
    email_address_field = remaining_wait().until(
        EC.visibility_of_element_located(
            (By.NAME, "emailaddress")
        )
    )
    expected_value = "" if target in ("emailaddress", "all") else "onlydrans@example.com"
    current_value = email_address_field.get_attribute("value") or ""
    if current_value != expected_value:
        enter(email_address_field, expected_value)
        print("emailaddress: updated")
    if target in ("emailaddress", "all"):
        empty_email_address_field = email_address_field
        assert not empty_email_address_field.get_attribute("value"), "Field is not empty"
    else:
        actual_value = email_address_field.get_attribute("value") or ""
        assert actual_value == "onlydrans@example.com", "Input mismatch"

    print("All test inputs verified.")


# Detect required field validation

def validation(target):
    # Native invalid events are captured at actual submission, including MUI hidden inputs.
    events = driver.execute_script('return window.__erfInvalid || []')
    for event in events:
        if event.get('missing') and (
            target == 'all'
            or event.get('key') == target
            or (target == 'type' and 'type' in event.get('key', '').lower())
        ):
            return event['message']
    locator = TYPE if target == 'type' else (By.NAME,target)
    if target == 'all':
        candidates = [e for key in FIELDS for e in driver.find_elements(By.NAME,key)] + driver.find_elements(*TYPE)
    else:
        candidates = driver.find_elements(*locator)
    for element in candidates:
        for container in element.find_elements(By.XPATH,"./ancestor::*[contains(@class,'MuiFormControl-root')][1]"):
            for error in container.find_elements(By.CSS_SELECTOR,'.MuiFormHelperText-root.Mui-error'):
                if error.is_displayed() and error.text.strip():
                    return error.text.strip()
    return ''


# Check submission result

def observe(target):
    if visible(SUCCESS):
        return 'FAILED', 'DEFECT: incomplete lead was created'
    message = validation(target)
    if message:
        return 'PASSED', 'Required-field validation: ' + message
    return False


# Execute individual test scenario

def run_case(target):
    start_timer()
    label = 'Type' if target == 'type' else 'All' if target == 'all' else FIELDS[target]
    scenario = 'Empty_Required_Fields_' + label
    prefix = scenario
    start = time.monotonic()
    print('\n' + '='*50 + '\n' + prefix)
    try:
        # Click Add New Lead and verify the form is displayed.
        ensure_form()
        # Leave the target field empty and enter valid values in the remaining fields.
        prepare(target)
        # Capture a screenshot of the completed test inputs.
        shot(prefix + '_Before')
        # Locate the SUBMIT button and check whether it is enabled.
        button = remaining_wait().until(EC.visibility_of_element_located(SUBMIT))
        driver.execute_script("window.__erfInvalid = [];")
        if not button.is_enabled():
            status, detail = 'FAILED', 'Submit disabled; required-field message not verified'
            message = validation(target)
            if message:
                status, detail = 'PASSED', 'Submit disabled: ' + message
        else:
            # Register the browser validation listener.
            driver.execute_script('''window.__erfInvalid = []; if (!window.__erfListener) { document.addEventListener('invalid', function(e){window.__erfInvalid.push({key:e.target.name || e.target.id || '',missing:e.target.validity.valueMissing,message:e.target.validationMessage});}, true); window.__erfListener = true; }''')
            # Click SUBMIT and verify the required-field validation result.
            button.click()
            status, detail = remaining_wait().until(lambda d: observe(target))
        if time.monotonic() > deadline:
            raise TimeoutException()
    # Mark the scenario FAILED if the 120-second limit is exceeded.
    except TimeoutException:
        status, detail = 'FAILED', 'TIMEOUT: scenario did not complete within 120 seconds'
    except Exception as error:
        status, detail = 'FAILED', f'AUTOMATION ERROR: {type(error).__name__}: {error}'
    print(f'{scenario}: {status}\n{detail}')
    # Record the test result and capture screenshot evidence.
    results.append([scenario,status,detail,round(time.monotonic()-start,2)])
    shot(prefix + '_' + status)
    if detail.startswith(('TIMEOUT:', 'AUTOMATION ERROR:')):
        raise RuntimeError('Stopped after uncertain scenario outcome; remaining tests not executed.')


# ==========================================
# MAIN TEST EXECUTION
# ==========================================

try:
    start_timer()
    login()
    print('PRECONDITION: PASSED')
    # ==========================================
    # STEP 7: LEAVE THE TYPE FIELD EMPTY, FILL THE OTHER REQUIRED FIELDS, AND SUBMIT
    # ==========================================

    run_case("type")

    # ==========================================
    # STEP 8: LEAVE THE LEAD NAME FIELD EMPTY, FILL THE OTHER REQUIRED FIELDS, AND SUBMIT
    # ==========================================

    run_case("name")

    # ==========================================
    # STEP 9: LEAVE THE PHONE NUMBER FIELD EMPTY, FILL THE OTHER REQUIRED FIELDS, AND SUBMIT
    # ==========================================

    run_case("phonenumber")

    # ==========================================
    # STEP 10: LEAVE THE STREET ADDRESS FIELD EMPTY, FILL THE OTHER REQUIRED FIELDS, AND SUBMIT
    # ==========================================

    run_case("streetaddress")

    # ==========================================
    # STEP 11: LEAVE THE CITY FIELD EMPTY, FILL THE OTHER REQUIRED FIELDS, AND SUBMIT
    # ==========================================

    run_case("city")

    # ==========================================
    # STEP 12: LEAVE THE POSTCODE FIELD EMPTY, FILL THE OTHER REQUIRED FIELDS, AND SUBMIT
    # ==========================================

    run_case("postcode")

    # ==========================================
    # STEP 13: LEAVE THE EMAIL ADDRESS FIELD EMPTY, FILL THE OTHER REQUIRED FIELDS, AND SUBMIT
    # ==========================================

    run_case("emailaddress")

    # ==========================================
    # STEP 14: LEAVE ALL SEVEN REQUIRED FIELDS EMPTY AND SUBMIT THE FORM
    # ==========================================

    run_case("all")

except Exception as error:
    print('EXECUTION STOPPED:', type(error).__name__, str(error))

# ==========================================
# FINAL TEST SUMMARY
# ==========================================

finally:
    # Record any scenarios that were not executed.
    for index,target in enumerate(SCENARIOS,1):
        if index > len(results):
            label = 'Type' if target == 'type' else 'All' if target == 'all' else FIELDS[target]
            results.append(['Empty_Required_Fields_'+label,'NOT EXECUTED','Previous navigation or login failed',0])
    # Export test results to CSV.
    with open(os.path.join(FOLDER,'TC-LGN-02_Test_Results.csv'),'w',newline='',encoding='utf-8-sig') as file:
        writer = csv.writer(file)
        writer.writerow(['Scenario','Status','Details','Seconds'])
        writer.writerows(results)
    # ==========================================
    # STEP 15: DISPLAY THE FINAL TEST RESULTS
    # ==========================================

    passed = sum(row[1] == "PASSED" for row in results)
    failed = sum(row[1] == "FAILED" for row in results)
    not_executed = sum(row[1] == "NOT EXECUTED" for row in results)
    timeout_failures = sum(
        row[1] == "FAILED" and row[2].startswith("TIMEOUT:")
        for row in results
    )
    automation_errors = sum(
        row[1] == "FAILED" and row[2].startswith("AUTOMATION ERROR:")
        for row in results
    )

    final_result = "PASSED" if passed == len(SCENARIOS) and failed == 0 else "FAILED"
    print()
    print("==========================================")
    print(f"TEST {final_result}")
    print("==========================================")
    print("Test Case ID: TC-LGN-02")
    print("Test Case: Empty Required Fields")
    print("Total Test Scenarios:", len(SCENARIOS))
    print("Passed:", passed)
    print("Failed:", failed)
    print("Not Executed:", not_executed)
    print("Timeout Failures:", timeout_failures)
    print("Automation Errors:", automation_errors)
    print("------------------------------------------")
    print("Test Result Details:")
    if final_result == "PASSED":
        print("All required-field validation scenarios passed.")
    else:
        print("One or more scenarios failed or were not executed.")
        for row in results:
            if row[1] == "FAILED":
                print(f"{row[0]}: {row[2]}")
    print("Screenshot evidence folder:", FOLDER)
    print("------------------------------------------")
    print(f"FINAL RESULT: {final_result}")
    print("==========================================")
    try:
        # Keep the browser open for verification.
        input('Press Enter to close the browser...')
    finally:
        driver.quit()
