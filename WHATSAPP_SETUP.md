# WhatsApp Cloud API Setup & Template Guide

This document outlines the WhatsApp Cloud API integration for sva.ai, including message templates to submit to Meta and instructions for obtaining API credentials and configuring webhooks.

---

## 1. Meta WhatsApp Templates

Submit these two templates in the **Meta WhatsApp Business Manager** (`business.facebook.com` > **WhatsApp Manager** > **Account Tools** > **Message Templates**).

### Template 1: `caregiver_invite`
- **Name**: `caregiver_invite`
- **Category**: `UTILITY`
- **Language**: `English` (`en`)
- **Header**: None
- **Body**:
  ```text
  Hi {{1}}, you have a new care request. Patient: {{2}}, needs {{3}} in {{4}}. Urgency: {{5}}. Can you take this?
  ```
- **Variables Sample**:
  - `{{1}}`: `Priya Sharma` (Caregiver Name)
  - `{{2}}`: `Daadi Devi` (Patient Name)
  - `{{3}}`: `nurse` (Care Type)
  - `{{4}}`: `South Delhi` (City / Location)
  - `{{5}}`: `same_day` (Urgency)
- **Buttons**: Quick reply buttons (2 buttons)
  - **Button 1**:
    - Type: Quick reply
    - Button Text: `Accept`
    - Payload: Dynamic payload passed via API: `ACCEPT_{match_id}`
  - **Button 2**:
    - Type: Quick reply
    - Button Text: `Decline`
    - Payload: Dynamic payload passed via API: `DECLINE_{match_id}`

---

### Template 2: `patient_confirmation`
- **Name**: `patient_confirmation`
- **Category**: `UTILITY`
- **Language**: `English` (`en`)
- **Header**: None
- **Body**:
  ```text
  Hi {{1}}, your caregiver {{2}} has accepted your {{3}} request and is {{4}}km away. They will contact you shortly.
  ```
- **Variables Sample**:
  - `{{1}}`: `Daadi Devi` (Patient Name)
  - `{{2}}`: `Priya Sharma` (Caregiver Name)
  - `{{3}}`: `nurse` (Care Type)
  - `{{4}}`: `2.1` (Distance in km)
- **Buttons**: None

---

## 2. Steps to Obtain Meta WhatsApp Credentials

Follow these steps in the Meta for Developers and Meta Business Suite dashboards:

### Step A: Access Meta for Developers
1. Log in to [Meta for Developers](https://developers.facebook.com/).
2. Go to **My Apps** and select your app (or create a new app of type **Business**).
3. If not already added, add **WhatsApp** to your app products.

### Step B: Get `WHATSAPP_PHONE_NUMBER_ID`
1. In your app dashboard sidebar, navigate to **WhatsApp** > **API Setup**.
2. Under **Step 1: Select phone numbers**, locate your **Phone number ID**.
3. Copy this numerical ID. Set it as `WHATSAPP_PHONE_NUMBER_ID` in your environment.

### Step C: Generate Permanent `WHATSAPP_TOKEN`
Temporary access tokens expire after 24 hours. For production:
1. Open [Meta Business Suite](https://business.facebook.com/settings).
2. Go to **Business Settings** > **Users** > **System Users**.
3. Click **Add** to create a new System User (Name: e.g. `sva-ai-backend`, Role: `Admin`).
4. Click **Add Assets**:
   - Under **Apps**, select your app and grant **Full Control**.
   - Under **WhatsApp Accounts**, select your WhatsApp Business Account and grant **Full Control**.
5. Click **Generate New Token**:
   - Select your app.
   - Choose token expiration: **Never** (Permanent Token).
   - Select the required permissions:
     - `whatsapp_business_messaging`
     - `whatsapp_business_management`
6. Click **Generate Token** and copy the resulting string immediately.
7. Set this token as `WHATSAPP_TOKEN` in your environment.

### Step D: Configure Webhooks
1. In Meta App Dashboard, navigate to **WhatsApp** > **Configuration**.
2. Click **Edit** next to **Webhook**:
   - **Callback URL**: `https://<your-deployed-domain>/webhook/whatsapp` (e.g., `https://sva-ai.onrender.com/webhook/whatsapp`)
   - **Verify Token**: Set a secure secret string matching `WHATSAPP_VERIFY_TOKEN` (e.g., `sva_whatsapp_verify_token_2026`).
3. Click **Verify and Save**. Meta will send a GET request to `/webhook/whatsapp` with challenge verification.
4. Under **Webhook fields**, click **Manage** and subscribe to **`messages`**.

---

## 3. Environment Variables Summary

Add the following to your Render environment configuration or `.env` file:

```env
WHATSAPP_TOKEN="EAAB..."
WHATSAPP_PHONE_NUMBER_ID="1000..."
WHATSAPP_VERIFY_TOKEN="sva_whatsapp_verify_token_2026"
```
