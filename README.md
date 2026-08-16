# To register missing persons Check out : 
## https://admin-officer-portal.up.railway.app/ 

## Officer Login Portal
<img width="1890" height="852" alt="image" src="https://github.com/user-attachments/assets/886d669a-4a1d-487c-9fe1-71735cbc49a1" />

## To register new case - first upload image of Missing person
<img width="1834" height="828" alt="image" src="https://github.com/user-attachments/assets/65bd0efe-278f-4333-8e15-3e797195f7e0" />
## 📋 Data Collection & Input Schema

To register a case in the Missing Person Detection System, the following data attributes are collected:

### 1. Missing Person Details

| Field Name | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| **Name** `*` | String | Required | Full name of the missing individual |
| **Father's Name** | String | Optional | Father's / Guardian's name |
| **Age** | Integer | Optional | Age in years |
| **Mobile Number** | String | 10 digits | Primary phone number of the missing person |
| **Aadhaar Card** | String | 12 digits | Unique identification number for record verification |
| **Address** | String | Optional | Residential address |
| **City** `*` | String | Required | City where the individual went missing / resides |
| **Birth Marks** | String | Optional | Identifiable physical marks, scars, or tattoos |
| **Last Seen** `*` | String | Required | Date, time, and specific location last spotted |
| **Description** | Text | Optional | Additional details (clothing, height, medical conditions) |

### 2. Complainant Details

| Field Name | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| **Complainant Name** `*` | String | Required | Full name of the person filing the report |
| **Complainant Phone** `*` | String | 10 digits, Required | Contact number for investigation updates |
| **Complainant Email** | String | Optional | Email address for digital notifications |

> `*` Indicates a mandatory field.

## All Cases list - can download whole data 
<img width="1851" height="658" alt="image" src="https://github.com/user-attachments/assets/949450b6-4abc-4715-adbd-aea779844cf3" />

# Public Portal : https://public-portal.up.railway.app/
<img width="765" height="825" alt="image" src="https://github.com/user-attachments/assets/324e7676-df09-44a7-9d64-dfab1053a470" />
