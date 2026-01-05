# Copyright 2019-2020 Sophos Limited
#
# Licensed under the GNU General Public License v3.0(the "License"); you may
# not use this file except in compliance with the License.
#
# You may obtain a copy of the License at:
# https://www.gnu.org/licenses/gpl-3.0.en.html
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS, WITHOUT
# WARRANTIES OR CONDITIONS OF ANY KIND, either express or
# implied. See the License for the specific language governing permissions and
# limitations under the License.
# Sophos_Central_Peripheral_Control.py
#
# By: Michael Curtis
# Date: 8 December 2025
# Version v2025.11.11
# README: This script is an unsupported solution provided by Sophos Professional Services

import requests
import csv
import configparser
# Import OS to allow to check which OS the script is being run on
import os
# Import datetime modules
from datetime import date
from datetime import datetime
from datetime import timedelta
# Import time to handle API request limits
import time
# Import getpass for Client Secret
import getpass

# Allows colour to work in Microsoft PowerShell
os.system("")

today = date.today()
now = datetime.now()
time_stamp = str(now.strftime("%d%m%Y_%H-%M-%S"))
# This list will hold all the sub estates
sub_estate_list = []
# This list will hold all the peripheral for the report
peripheral_list = []
# This list will hold all the peripheral control policies
peripheral_control_policies_list = []

start_time = time.time()
script_start_time = time.time()


class bcolours:
    HEADER = '\033[95m'
    OKBLUE = '\033[94m'
    OKCYAN = '\033[96m'
    OKGREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'
    UNDERLINE = '\033[4m'


# Get Access Token - JWT in the documentation
def get_bearer_token(client, secret, url):
    d = {
        'grant_type': 'client_credentials',
        'client_id': client,
        'client_secret': secret,
        'scope': 'token'
    }
    request_token = requests.post(url, auth=(client, secret), data=d)
    json_token = request_token.json()
    if request_token.status_code != 200:
        print(
            f"{bcolours.FAIL}Failed to get token. Check you API keys and network connection to Sophos Central: Code {request_token.status_code}{bcolours.ENDC}")
        sys.exit(1)
    headers = {'Authorization': f"Bearer {json_token['access_token']}"}
    return headers


def get_whoami():
    # We now have our JWT Access Token. We now need to find out if we are a Partner or Organization
    # Partner = MSP
    # Organization = Sophos Central Enterprise Dashboard
    # The whoami URL
    whoami_url = 'https://api.central.sophos.com/whoami/v1'
    request_whoami = requests.get(whoami_url, headers=headers)
    whoami = request_whoami.json()
    # MSP or Sophos Central Enterprise Dashboard
    # We don't use this variable in this script. It returns the organization type
    organization_type = whoami["idType"]
    if whoami["idType"] == "partner":
        organization_header = "X-Partner-ID"
    elif whoami["idType"] == "organization":
        organization_header = "X-Organization-ID"
    else:
        organization_header = "X-Tenant-ID"
    organization_id = whoami["id"]
    # The region_url is used if Sophos Central is a tenant
    region_url = whoami.get('apiHosts', {}).get("dataRegion", None)
    return organization_id, organization_header, organization_type, region_url


def get_all_sub_estates():
    # Add X-Organization-ID to the headers dictionary
    headers[organization_header] = organization_id
    # URL to get the list of tenants
    # Request all tenants
    base_url = f"{'https://api.central.sophos.com/'}{organization_type}{'/v1/tenants?pageTotal=True'}"
    request_sub_estates = requests.get(base_url, headers=headers)
    # Convert to JSON
    sub_estate_json = request_sub_estates.json()
    # Find the number of pages we will need to search to get all the sub estates
    total_pages = sub_estate_json["pages"]["total"]
    # Set the keys you want in the list
    sub_estate_keys = ('id', 'name', 'dataRegion', 'showAs')
    while total_pages != 0:
        # Paged URL https://api.central.sophos.com/organization/v1/tenants?page=2 add total pages in a loop
        request_sub_estates = requests.get(
            f"{'https://api.central.sophos.com/'}{organization_type}{'/v1/tenants?page='}{total_pages}",
            headers=headers)
        sub_estate_json = request_sub_estates.json()
        # Add the tenants to the sub estate list
        for all_sub_estates in sub_estate_json["items"]:
            # Make a temporary Dictionary to be added to the sub estate list
            sub_estate_dictionary = {key: value for key, value in all_sub_estates.items() if key in sub_estate_keys}
            sub_estate_list.append(sub_estate_dictionary)
            print(f"Sub Estate - {sub_estate_dictionary['showAs']}. Sub Estate ID - {sub_estate_dictionary['id']}")
        total_pages -= 1
    # Remove X-Organization-ID from headers dictionary. We don't need this anymore
    del headers[organization_header]
    # Print list of sub estates
    for index, sub_estate_name in enumerate(sub_estate_list):
        print(index, "-", sub_estate_name)
    if show_sse_menu == 1:
        # Choose the sub estate you want to audit
        choice = input("Which sub estate do you want to audit? Enter the number or A for all: ")
        if choice.lower() != 'a':
            choice = int(choice)
            # print(sub_estate_list[choice])
            # Get the sub estate details from sub_estate_list
            temp = sub_estate_list[choice]
            # Clear the list. At this point it contains all the sub estates
            sub_estate_list.clear()
            # Add the sub estate you want to audit back into the empty sub_estate_list
            sub_estate_list.append(temp)
    print(f"Sub Estates Found: {(len(sub_estate_list))}")


# def get_all_computers(sub_estate_token, url, sub_estate_name, alerts_url):
#     global headers
#     global start_time
#     # Get all Computers from sub estates
#     # Add pageSize to url and the view of full
#     pagesize = 500
#     # Store the base URL before it is changed to get all the computers
#     # Comes in useful for other queries, for example AAP
#     base_url = url
#     url = f"{url}{'/endpoints?pageSize='}{pagesize}{'&view=full'}"
#     computers_url = url
#     # Loop while the page_count is not equal to 0. We have more computers to query
#     page_count = 1
#     # Count the machines in the sub estate
#     machines_in_sub_estate = 0
#     # Get all the alerts from the console
#     if include_alerts == 1:
#         get_all_alerts(sub_estate_token, alerts_url, sub_estate_name)
#     while page_count != 0:
#         # Script Runtime
#         time_since_start = time.time()
#         token_time = (time_since_start - start_time)
#         # Sub estate to be searched
#         # Add X-Tenant-ID to the headers dictionary
#         headers['X-Tenant-ID'] = sub_estate_token
#         # Should the token be refreshed. Check after 30 minutes
#         if token_time >= 1800:
#             # print(f"Old Header - {headers}")
#             headers = get_bearer_token(client_id, client_secret, token_url)
#             headers['X-Tenant-ID'] = sub_estate_token
#             # print(f"New Header - {headers}")
#             start_time = time.time()
#         # Request all Computers
#         # Counters to handle API request limits
#         retry_counter = 0
#         retry_delay = 5
#         retry_max = 10
#         request_computers = requests.get(computers_url, headers=headers)
#         while request_computers.status_code == 429:
#             request_computers = requests.get(computers_url, headers=headers)
#             print(f" -> Get_All_Computers GET (already found computers={machines_in_sub_estate}) "
#                   f"result: {request_computers.status_code}")
#             if request_computers.status_code == 200:
#                 break
#             if request_computers.status_code != 429:
#                 print(f" -> ERROR {request_computers.status_code} {request_computers.reason} -> ABORT")
#                 error_occurred = True
#                 return
#             # status_code == 429 - do retry after X seconds till max retry amount reached
#             retry_counter = retry_counter + 1
#             if retry_counter > retry_max:
#                 print(
#                     f" -> ERROR {request_computers.status_code} {request_computers.reason} -> "
#                     f"Maximum retries ({retry_max}) reached. -> ABORT")
#                 error_occurred = True
#                 return
#             print(
#                 f" -> ERROR {request_computers.status_code} {request_computers.reason} -> "
#                 f"Wait {retry_delay} seconds and do {retry_counter}. retry")
#             time.sleep(retry_delay)
#         if request_computers.status_code == 400:
#             print(request_computers.status_code)
#         if request_computers.status_code == 403:
#             print(f"No access to sub estate - {sub_estate_name}. Status Code - {request_computers.status_code}")
#             # Making a dictionary as we have no access to this sub estate
#             computer_dictionary = {'hostname': 'No access', 'Sub Estate': sub_estate_name}
#             computer_list.append(computer_dictionary)
#             break
#         # Convert to JSON
#         computers_json = request_computers.json()
#         # Set the keys you want in the list
#         computer_keys = ('id',
#                          'hostname',
#                          'lastSeenAt',
#                          'threats',
#                          'service_health',
#                          'health',
#                          'tamperProtectionEnabled',
#                          'ipv4Addresses',
#                          'associatedPerson',
#                          'Sub Estate',
#                          'os',
#                          'majorVersion',
#                          'type',
#                          )
#         # Add the computers to the computers list
#         for all_computers in computers_json["items"]:
#             works = 0
#             # Make a temporary Dictionary to be added to the sub estate list
#             computer_dictionary = {key: value for key, value in all_computers.items() if key in computer_keys}
#             # If no hostname is returned add unknown
#             if 'hostname' not in computer_dictionary.keys():
#                 computer_dictionary['hostname'] = 'Unknown'
#                 continue
#             # If a machine fails, uncomment the line below to print machine names
#             print(f"Checking computer name: {bcolours.OKBLUE}{computer_dictionary['hostname']}{bcolours.ENDC} - {request_computers.status_code}")
#             # This line allows you to debug on a certain computer. Add computer name
#             if debug_machine in computer_dictionary['hostname']:
#                 print('Add breakpoint here')
#             # Sends the last seen date to get_days_since_last_seen and converts this to days
#             if 'lastSeenAt' in computer_dictionary.keys():
#                 computer_dictionary['Last_Seen'] = get_days_since_last_seen(computer_dictionary['lastSeenAt'])
#                 works = 1
#             if works == 0:
#                 # API is returning incomplete machine fields
#                 computer_dictionary['hostname'] = 'Unknown'
#                 # Don't add sub estate if the console is a tenant
#                 if organization_type != "tenant":
#                     computer_dictionary['Sub Estate'] = sub_estate_name
#                 computer_dictionary['Machine_URL'] = 'N/A'
#                 computer_list.append(computer_dictionary)
#                 continue
#             if 'health' in computer_dictionary.keys():
#                 if 'status' in computer_dictionary['health']['services']:
#                     computer_dictionary['service_health'] = computer_dictionary['health']['services']['status']
#                     # Make a list of service found to make it easier to remove
#                     for services in all_computers['health']['services']['serviceDetails']:
#                         service_name = services['name']
#                         if service_name == 'Sophos Modern Web Intelligence':
#                             print()
#                     # Loops through each server and returns the status
#                     if full_services_list == 1:
#                         for services in all_computers['health']['services']['serviceDetails']:
#                             service_name = services['name']
#                             computer_dictionary[service_name] = services['status']
#                             if service_name == "SophosWebNetworkExtension":
#                                 print('Add breakpoint here')
#                 else:
#                     computer_dictionary['service_health'] = 'investigate'
#                 if 'status' in computer_dictionary['health']['threats']:
#                     computer_dictionary['threats'] = computer_dictionary['health']['threats']['status']
#                 else:
#                     computer_dictionary['threats'] = 'investigate'
#                 # Any filtering you want to do has to done above this line as it changes the health dictionary
#                 computer_dictionary['health'] = computer_dictionary['health']['overall']
#
#             try:
#                 # Check the platform key exists
#                 computer_dictionary['os']['platform']
#                 # Check to see if the key value for platform returns Mac.
#                 # If so make the OS key equal the Mac version else return the platform name for Windows and Linx
#                 if 'os' in computer_dictionary.keys():
#                     if 'macOS' in computer_dictionary['os']['platform']:
#                         computer_dictionary['os'] = str(computer_dictionary['os']['platform']) + ' ' + str(
#                             computer_dictionary['os']['majorVersion']) + '.' + str(
#                             computer_dictionary['os']['minorVersion']) + '.' + str(computer_dictionary['os']['build'])
#                     else:
#                         # Add the build number if the OS is Windows and build number exists
#                         # Checks the os name is returned. If not add unknown
#                         try:
#                             computer_dictionary['os']['name']
#                             if 'Windows' in computer_dictionary['os']['name'] and 'build' in \
#                                     computer_dictionary['os'] and windows_build_version == 1:
#                                 computer_dictionary['windows_build'] = (computer_dictionary['os']['build'])
#                             computer_dictionary['os'] = computer_dictionary['os']['name']
#                         except:
#                             computer_dictionary['os'] = 'Unknown'
#             except KeyError:
#                  computer_dictionary['os'] = 'Unknown'
#             # Add Cloud fields if the server is in Azure, AWS or GCP via Sophos Central
#             # Checks to see if the instanceid is present in the cloud key
#             try:
#                 all_computers['cloud']['instanceId']
#                 # Checks to see if the cloud servers are required for the report
#                 if cloud_servers == 1:
#                     computer_dictionary['provider'] = all_computers['cloud']['provider']
#                     computer_dictionary['instanceid'] = all_computers['cloud']['instanceId']
#             except KeyError:
#                 # Checks to see if the cloud servers are required for the report.
#                 # If the key is missing for some reason add nothing
#                 if cloud_servers == 1:
#                     computer_dictionary['provider'] = ''
#                     computer_dictionary['instanceid'] = ''
#             # If a user is returned tidy up the value. It is checking for the key being present
#             if 'associatedPerson' in computer_dictionary.keys():
#                 computer_dictionary['associatedPerson'] = computer_dictionary['associatedPerson']['viaLogin']
#             # Checks to see if there is an encryption status
#             if 'encryption' in all_computers.keys():
#                 # I don't think this is the best code.
#                 # The encryption status is a dictionary, with a list, another dictionary, then the status
#                 # At present this just reports one drive. The first one in the list. 0
#                 encryption_status = all_computers['encryption']['volumes']
#                 # Checks to see if the volume is returned correctly. Sometimes encryption is returned with no volume
#                 try:
#                     volume_returned = encryption_status[0]
#                     computer_dictionary['encryption'] = (encryption_status[0]['status'])
#                 except IndexError:
#                     computer_dictionary['encryption'] = 'Unknown'
#             # Checks to see if the machine is in a group
#             if 'group' in all_computers.keys():
#                 computer_dictionary['group'] = all_computers['group']['name']
#             # Checks if capabilities returns more than nothing
#
#             # if len(all_computers['capabilities']) != 0: - old code
#             if 'capabilities' in all_computers.keys():
#                 computer_dictionary['capabilities'] = all_computers['capabilities']
#             # Get installed products
#             # Check if assignedProducts exists. It only works with Windows machines
#             if 'assignedProducts' in all_computers.keys():
#                 for products in all_computers['assignedProducts']:
#                     # This loops through the product names and gets the versions. We may not add these to the report
#                     product_names = products['code']
#                     if product_names != "endpointProtection":
#                         computer_dictionary[product_names] = products['status']
#                         product_version_name = f"v_{product_names}"
#                         if products['status'] == 'installed' and versions == 1:
#                             # Work around missing version
#                             if 'version' in products:
#                                 computer_dictionary[product_version_name] = products['version']
#             if 'type' in computer_dictionary.keys():
#                 if organization_type == "tenant":
#                     # Provides direct link to the machines if the Sophos Central console is a tenant
#                     # Also returns the id used in the Sophos Central GUI
#                     computer_dictionary['Machine_URL'], computer_dictionary['gui_id'] = \
#                         make_valid_client_id(computer_dictionary['type'],
#                                              computer_dictionary['id'])
#                 else:
#                     computer_dictionary['Machine_URL'], computer_dictionary['gui_id'] = \
#                         make_valid_client_id(computer_dictionary['type'],
#                                              computer_dictionary['id'])
#                     # Replace the URL as not helpful for Sophos Central Enterprise Dashboard or Partner
#                     computer_dictionary['Machine_URL'] = 'N/A'
#                     # Adds the sub estate name to the computer dictionary
#                     # only if the console is Sophos Central Enterprise Dashboard or MSP
#                     computer_dictionary['Sub Estate'] = sub_estate_name
#             # Checks if we want the MAC Address reported and the MAC Address is returned
#             if mac_address == 1 and 'macAddresses' in all_computers:
#                 computer_dictionary['macAddresses'] = all_computers['macAddresses']
#             # Get AAP state
#             if Show_AAP_Status == 1:
#                 aap_active, aap_activated_by,aap_last_updated,aap_expires = get_aap_status(computer_dictionary['id'], base_url)
#                 computer_dictionary['AAP_Active'] = aap_active
#                 computer_dictionary['AAP_Activated_By'] = aap_activated_by
#                 computer_dictionary['AAP_Last_Updated'] = aap_last_updated
#                 computer_dictionary['AAP_Expires'] = aap_expires
#             # Add the alerts to the report is the configuration file is set to 1
#             if include_alerts == 1:
#             # print(f"Add Alerts to the report")
#                 medium_alert_count, high_alert_count, list_of_computer_medium_alerts, list_of_computer_high_alerts = \
#                     get_machine_alerts(computer_dictionary['id'], computer_dictionary['hostname'], sub_estate_name)
#                 alert_count = 0
#                 # Finds the first column for high alerts. EDB and Single console have different number of columns
#                 high_alert_start_column = report_column_order.index('tamperProtectionEnabled') + 2
#                 for alert in list_of_computer_high_alerts:
#                     computer_dictionary[f"high_alerts_{alert_count}"] = alert
#                     # Checks to see if another alert column is needed
#                     if f'high_alerts_{alert_count}' not in report_column_order:
#                         # Adds the Alert to the column order list in the right place.
#                         # Starts at the column after Tamper Enabled
#                         report_column_order.insert(high_alert_start_column + alert_count, f"high_alerts_{alert_count}")
#                         # Adds the alert column name list in the right place. Starts at the column after Tamper Enabled
#                         report_column_names.insert(high_alert_start_column + alert_count,
#                                                    f"High Alert No. {alert_count + 1}")
#                     alert_count += 1
#                 alert_count = 0
#                 # Finds the first column for medium alerts. We don't know how many highs we will have
#                 medium_alert_start_column = report_column_order.index('number_medium_alerts') + 1
#                 for alert in list_of_computer_medium_alerts:
#                     computer_dictionary[f"medium_alerts_{alert_count}"] = alert
#                     # Checks to see if another alert column is needed
#                     if f'medium_alerts_{alert_count}' not in report_column_order:
#                         # Adds the Alert to the column order list in the right place. Starts at column 17
#                         report_column_order.insert(medium_alert_start_column + alert_count,
#                                                    f"medium_alerts_{alert_count}")
#                         # Adds the alert column name list in the right place. Starts at column 17
#                         report_column_names.insert(medium_alert_start_column + alert_count,
#                                                    f"Medium Alert No. {alert_count + 1}")
#                     alert_count += 1
#                 # Adds the result of the get_machine_alerts to the computer_dictionary
#                 # Adds the result of the get_machine_alerts to the computer_dictionary
#                 # Making sure there a count of zero is not added to the number of alerts column
#                 if high_alert_count != 0:
#                     computer_dictionary['number_high_alerts'] = high_alert_count
#                 if medium_alert_count != 0:
#                     computer_dictionary['number_medium_alerts'] = medium_alert_count
#                 # Check Health key is present to add extra Alerts
#                 # These alerts are added by this script and not by Sophos Central
#                 if 'health' in computer_dictionary:
#                     # Adding details to the report where the Alert count is zero as the Health status is not good
#                     # This has been caused by Event that did not trigger an Alert
#                     if high_alert_count == 0:
#                     # Bad, Good, Bad
#                         if 'good' != computer_dictionary['service_health']:
#                              high_alert_count += 1
#                              list_of_computer_high_alerts.append('Broken Service(s)')
#                      # Adding bad Threat to the high alert column as this is not an Alert
#                      # Bad, Bad, Good
#                         if 'bad' == computer_dictionary['threats']:
#                             high_alert_count += 1
#                             list_of_computer_high_alerts.append('Investigation Required')
#                      # Adding Bad, Good, Good to the report
#                         if 'bad' == computer_dictionary['health'] and computer_dictionary['threats'] == 'good' \
#                              and computer_dictionary['service_health'] == 'good':
#                             high_alert_count += 1
#                             list_of_computer_high_alerts.append('Investigation Required')
#                     if medium_alert_count == 0:
#                      # Adding Suspicious, Good, Good to the report
#                         if 'suspicious' == computer_dictionary['health'] and computer_dictionary['threats'] == 'good' \
#                                 and computer_dictionary['service_health'] == 'good':
#                          medium_alert_count += 1
#                          list_of_computer_medium_alerts.append('Investigation Required')
#                 alert_count = 0
#                 # Finds the first column for high alerts. EDB and Single console have different number of columns
#                 high_alert_start_column = report_column_order.index('tamperProtectionEnabled') + 2
#                 for alert in list_of_computer_high_alerts:
#                     computer_dictionary[f"high_alerts_{alert_count}"] = alert
#                     # Checks to see if another alert column is needed
#                     if f'high_alerts_{alert_count}' not in report_column_order:
#                          # Adds the Alert to the column order list in the right place.
#                          # Starts at the column after Tamper Enabled
#                          report_column_order.insert(high_alert_start_column + alert_count, f"high_alerts_{alert_count}")
#                          # Adds the alert column name list in the right place. Starts at the column after Tamper Enabled
#                          report_column_names.insert(high_alert_start_column + alert_count,
#                                                     f"High Alert No. {alert_count + 1}")
#                     alert_count += 1
#                 alert_count = 0
#                 # Finds the first column for medium alerts. We don't know how many highs we will have
#                 medium_alert_start_column = report_column_order.index('number_medium_alerts') + 1
#                 for alert in list_of_computer_medium_alerts:
#                     computer_dictionary[f"medium_alerts_{alert_count}"] = alert
#                     # Checks to see if another alert column is needed
#                     if f'medium_alerts_{alert_count}' not in report_column_order:
#                     # Adds the Alert to the column order list in the right place. Starts at column 17
#                         report_column_order.insert(medium_alert_start_column + alert_count,
#                                                     f"medium_alerts_{alert_count}")
#                     # Adds the alert column name list in the right place. Starts at column 17
#                         report_column_names.insert(medium_alert_start_column + alert_count,
#                                                     f"Medium Alert No. {alert_count + 1}")
#                     alert_count += 1
#                  # Adds the result of the get_machine_alerts to the computer_dictionary
#                  # Making sure there are no 0 counts in the report
#                 if high_alert_count != 0:
#                     computer_dictionary['number_high_alerts'] = high_alert_count
#                 if medium_alert_count != 0:
#                     computer_dictionary['number_medium_alerts'] = medium_alert_count
#                 if include_sse_id == 1:
#                     computer_dictionary['Sub EstateID'] = sub_estate_token
#             # Add all machines
#             if list_machines_with_issues_only == 0:
#                 # If list_machines_in_group is empty add the machines
#                 if list_machines_in_group[0] == "":
#                     computer_list.append(computer_dictionary)
#                 elif 'group' in computer_dictionary and computer_dictionary['group'] in list_machines_in_group:
#                     computer_list.append(computer_dictionary)
#             # Add machine if health is not good and listing only broken machine
#             elif 'health' in computer_dictionary and computer_dictionary['health'] != 'good':
#                 if list_machines_in_group[0] == "":
#                     computer_list.append(computer_dictionary)
#                 elif 'group' in computer_dictionary and computer_dictionary['group'] in list_machines_in_group:
#                     computer_list.append(computer_dictionary)
#             # Adding machines with no health and listing only broken machines
#             elif 'health' not in computer_dictionary:
#                 if list_machines_in_group == "":
#                     computer_list.append(computer_dictionary)
#                 elif 'group' in computer_dictionary and computer_dictionary['group'] in list_machines_in_group:
#                     computer_list.append(computer_dictionary)
#         # Check to see if you have more than one page of machines by checking if nextKey exists
#         # We need to check if we need to page through lots of computers
#         if 'nextKey' in computers_json['pages']:
#             next_page = computers_json['pages']['nextKey']
#             # Change URL to get the next page of computers
#             # Example https://api-us01.central.sophos.com/endpoint/v1/endpoints?pageFromKey=<next-key>
#             computers_url = f"{url}{'&pageFromKey='}{next_page}"
#             # Add the number of machines on this page
#             machines_in_sub_estate += len(computers_json['items'])
#         else:
#             # Add the number of machines on the last page
#             machines_in_sub_estate += len(computers_json['items'])
#             # If we don't get another nextKey set page_count to 0 to stop looping
#             page_count = 0
#     if machines_in_sub_estate == 0:
#         # Making a dictionary as no dictionary made due to no machines in the sub estate
#         computer_dictionary = {'hostname': 'Empty sub estate', 'Sub Estate': sub_estate_name}
#         computer_list.append(computer_dictionary)
#     # print(url)
#     print(f'Checked sub estate - {sub_estate_name}. Machines in sub estate {machines_in_sub_estate}')
#     return machines_in_sub_estate


def read_config():
    config = configparser.ConfigParser()
    config.read('Sophos_Central_Peripheral_Control.config')
    # config.read('Sophos_Central_Health.config')
    config.sections()
    client_id = config['DEFAULT']['ClientID']
    client_secret = config['DEFAULT']['ClientSecret']
    if client_secret == '':
        client_secret = getpass.getpass(prompt='Enter Client Secret: ', stream=None)
    report_name = config['REPORT']['ReportName']
    report_file_path = config['REPORT']['ReportFilePath']
    all_devices = config.getint('EXTRA_FIELDS', 'all_devices')
    # Checks if the last character of the file path contains a \ or / if not add one
    if not report_file_path.endswith(('\\', '/')):
        report_file_path = report_file_path + os.sep
    return (client_id, client_secret, report_name, report_file_path, all_devices)


def get_peripheral_control_policies(sub_estate_token, url, sub_estate_name):
    global headers
    global start_time
    # Get all Peripheral from sub estates
    # Add pageSize to url and the view of full
    pagesize = 200
    # Start on Page 1
    page_count = 1

    # Policy Types
    Policy_Types = ["peripheral-control",
                    "server-peripheral-control"
                    ]

    # Store the base URL before it is changed to get all the computers
    # Comes in useful for other queries, for example AAP
    # base_url = url
    # url = f"{url}{'/endpoints?pageSize='}{pagesize}{'&view=full'}"
    while True:
        peripheral_policies_url = f"{url}{f'/endpoint/v1/policies?policyType=peripheral-control&page={page_count}&pageTotal=true&pageSize={pagesize}'}"
        headers['X-Tenant-ID'] = sub_estate_token
        peripheral_policies = requests.get(peripheral_policies_url, headers=headers)
        peripheral_policies_url_json = peripheral_policies.json()
        total_pages = peripheral_policies_url_json["pages"]["total"]
        if peripheral_policies_url_json['pages']['total'] != 0:
            # Process ALL items on the current page
            for all_peripheral_control_policies in peripheral_policies_url_json["items"]:
                peripheral_control_policies_list.append(all_peripheral_control_policies)
            print(f"Getting policy page {page_count} of {peripheral_policies_url_json['pages']['total']} ")
        # Check if there are more pages
        if page_count >= total_pages:
            break
        page_count += 1
        # print(f'{page_count}')
    print()


def get_peripherals(sub_estate_token, url, sub_estate_name):
    global headers
    global start_time
    # Get all Peripheral from sub estates
    # Add pageSize to url and the view of full
    pagesize = 1000
    # Start on Page 1
    page_count = 1
    # Store the base URL before it is changed to get all the computers
    # Comes in useful for other queries, for example AAP
    # base_url = url
    # url = f"{url}{'/endpoints?pageSize='}{pagesize}{'&view=full'}"

    while True:

        # Retry code
        retry_counter = 0
        retry_max = 10
        base = 1  # Base backoff time in seconds
        cap = 30  # Max backoff time in seconds

        while True:
            peripherals_url = f"{url}{f'/endpoint/v1/settings/peripheral-control/peripherals?page={page_count}&pageTotal=true&pageSize={pagesize}'}"
            headers['X-Tenant-ID'] = sub_estate_token
            peripherals_url = requests.get(peripherals_url, headers=headers)
            status = peripherals_url.status_code

            # Convert to JSON
            peripherals_url_json = peripherals_url.json()

            if status == 200:
                print(
                    f"{bcolours.OKBLUE} -> Getting all peripherals.{bcolours.ENDC} {bcolours.OKGREEN}Status Code: {status}{bcolours.ENDC}")
                break
            if request_computers.status_code == 400:
                print(f" -> {bcolours.FAIL}ERROR {status} {request_computers.reason} -> ABORT{bcolours.ENDC}")
                break
            if request_computers.status_code == 403:
                break
            if status not in (429, 500, 504):
                print(f" -> {bcolours.FAIL}ERROR {status} {request_computers.reason} -> ABORT{bcolours.ENDC}")
                error_occurred = True
                return
            retry_counter += 1
            if retry_counter > retry_max:
                print(
                    f" -> {bcolours.FAIL}ERROR {status} {request_computers.reason} -> Maximum retries ({retry_max}) reached. -> ABORT{bcolours.ENDC}")
                error_occurred = True
                return

            # Exponential backoff with jitter
            max_delay = min(cap, base * (2 ** retry_counter))
            delay = random.uniform(0, max_delay)

            print(
                f" -> {bcolours.FAIL}ERROR {status} {request_alerts.reason} -> Waiting {delay:.2f} seconds (attempt {retry_counter}){bcolours.ENDC}")
            time.sleep(delay)

        print(
            f"Getting page {page_count} of {peripherals_url_json["pages"]["total"]}. Status code - {peripherals_url.status_code}")
        total_pages = peripherals_url_json["pages"]["total"]
        if peripherals_url_json['pages']['total'] != 0:
            # Process ALL items on the current page
            # print(f"Getting page {page_count} of {peripherals_url_json["pages"]["total"]}")
            for all_peripherals in peripherals_url_json["items"]:
                # print(f"Saving peripherals")
                peripheral_list.append(all_peripherals)
        # Check if there are more pages
        if page_count >= total_pages:
            break
        page_count += 1
        # print(f'{page_count}')
    print()


client_id, client_secret, report_name, report_file_path, all_devices = read_config()
token_url = 'https://id.sophos.com/api/v2/oauth2/token'
headers = get_bearer_token(client_id, client_secret, token_url)
organization_id, organization_header, organization_type, region_url = get_whoami()
# report_column_names, report_column_order = report_field_names()
all_machines_count = 0

if organization_type != "tenant":
    print(f"Sophos Central is a {organization_type}")
    # Use the line below if you want to check the EDB directly and NOT each sub estate
    # Line below does not work yet
    # test_api_url(organization_id,region_url,organization_type)
    get_all_sub_estates()
    # fieldnames, order, versions = report_field_names()
    for sub_estates_in_list in range(len(sub_estate_list)):
        sub_estate = sub_estate_list[sub_estates_in_list]
        # Debug - If you want to test one particular sub estate put the ID in the line below and uncomment the line
        # sub_estate['id'] = ''
        total_machines = get_all_computers(sub_estate['id'],
                                           f"{'https://api-'}{sub_estate['dataRegion']}"
                                           f"{'.central.sophos.com/endpoint/v1'}",
                                           sub_estate['showAs'],
                                           f"{'https://api-'}{sub_estate['dataRegion']}"
                                           f"{'.central.sophos.com/common/v1/alerts?pageSize=100'}"
                                           )
        all_machines_count += total_machines
        if split_edb_reports == 1:
            # Check Sub Estate does not have an / in the name
            if "/" in sub_estate['showAs']:
                sub_estate['showAs'] = sub_estate['showAs'].replace("/", "-")
                print(sub_estate['showAs'])
            # Change the report name to the sub estate name
            report_name = f"{sub_estate['showAs']}{'_'}"
            print(f"Printing sub estate - {report_name}")
            print_report()
            # Reset report columns ready for next report
            report_column_names, report_column_order = report_field_names()
            # Clear lists ready for next report
            computer_list.clear()
            list_of_high_alerts.clear()
            list_of_medium_alerts.clear()
            print(f"Total Number Of Machines: {all_machines_count}")
    if split_edb_reports == 0:
        print(f"Total Number Of Machines: {all_machines_count}")
        print_report()
else:
    # report_column_names, report_column_order = report_field_names()
    print(f"Sophos Central is a {organization_type}")
    # Removes sub estate name from report if the console is a single tenant
    # report_column_names.remove('Sub Estate')
    # report_column_order.remove('Sub Estate')
    # get_peripherals(organization_id,f"{region_url}{'/endpoint/v1'}",
    #                                   organization_type,
    #                                   f"{region_url}{'/common/v1/alerts?pageSize=100'}"
    #                                   )
    get_peripheral_control_policies(organization_id, region_url, organization_type)
    get_peripherals(organization_id, region_url, organization_type)
end_time = time.time()
print(f"Script run time - {timedelta(seconds=end_time - script_start_time)}")