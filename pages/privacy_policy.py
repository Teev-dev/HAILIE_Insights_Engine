import streamlit as st

st.set_page_config(
    page_title="Privacy and Use Policy | HAILIE TSM Insights",
    page_icon=":material/lock:",
    layout="centered"
)

st.title("Privacy and Use Policy")

st.markdown("""
**Last Updated:** December 2026

---

## Introduction

Welcome to HAILIE TSM Insights Engine. We are committed to protecting your privacy and ensuring the security of any information you provide while using our service. This Privacy Policy explains how we collect, use, and safeguard your information. HAILIE is an independent, vendor-neutral initiative. There are no sales pitches or hidden agendas.

---

## Information We Collect

### Automatically Collected Information
When you use our analytics platform, we may automatically collect:
- Browser type and version
- Device type (mobile/desktop)
- Session duration and interaction patterns
- Anonymized usage statistics for service improvement

### Information You Provide
- Provider selection preferences
- Search queries within the application
- Any feedback or communications you submit

### If You Use the Feedback Form
When you send a report or suggestion through the form on the dashboard, we receive:
- What you wrote, and the type of report you chose
- The landlord and dataset you were looking at, if any
- Your email address, only if you choose to give it

The report is sent by email, through the email delivery service Resend, to the person who maintains this tool. Resend is based in the United States. Your email address is used only so we can reply to you. The dashboard does not store your report or your email address, and does not record them in its logs. You can send a report without giving an email address. Please do not include personal or resident details in a report.

---

## How We Use Your Information

We use the collected information to:
- Provide and improve our analytics services
- Enhance user experience and platform performance
- Generate aggregated, anonymized insights about service usage
- Respond to your inquiries and support requests

---

## Data Security

We implement appropriate technical and organizational measures to protect your information, including:
- Secure data transmission protocols
- Access controls and authentication measures
- Regular security assessments and updates

---

## Data Retention

We retain usage data only for as long as necessary to provide our services and fulfill the purposes outlined in this policy. Anonymized aggregate data may be retained indefinitely for analytical purposes.

---

## Third-Party Services

Our platform may utilize third-party services for:
- Hosting and infrastructure
- Analytics and performance monitoring

These providers are bound by their own privacy policies and data protection obligations.

---

## Your Rights

You have the right to:
- Request information about data we hold about you
- Request correction of inaccurate information
- Request deletion of your data where applicable
- Withdraw consent for data processing

---

## Cookies and Tracking

Our application may use session cookies to:
- Maintain your session state
- Remember your preferences during a session
- Improve service performance

---

## Using these insights responsibly

TSM Insights is a free tool built by volunteers. It presents the Tenant Satisfaction Measures published by the Regulator of Social Housing. It is independent of the Regulator and is not endorsed by it.

**What the tool is for**

- Helping landlords, boards and residents see where a landlord stands, how its results have changed and where to look first.
- Starting a conversation that is then tested against other evidence.

**What the tool is not**

- It is not a judgement on the quality of a landlord or its staff.
- It is not a league table. Ranks are shown so that a landlord can understand its own position among similar landlords.
- It is not a prediction of any regulatory judgement or grading.

**Limits you should know about**

- **Collection method.** Landlords choose how to survey their tenants, and average scores differ between methods. The Regulator describes the method used as fundamental context for assessing a landlord's scores ([2025/26 headline report](https://www.gov.uk/government/statistics/tenant-satisfaction-measures-202526/tenant-satisfaction-measures-202526-headline-report)). Each landlord's main survey method is shown beside its name. The tool does not adjust for it.
- **Context.** The tool does not adjust for the type or age of homes, local deprivation, tenant demographics or how difficult a service is to deliver.
- **Margin of error.** Every score is a survey estimate. Small differences may not be real.
- **Small peer groups.** You can narrow the peer group down to as few as 5 landlords, and never fewer: groups smaller than 5 are never used, because a comparison with so few landlords is not reliable enough to act on. In a group of 5 to 9, one landlord's result moves every position noticeably. This is an expected limitation of the analysis, not an error. Read ranks and percentiles in a small group as a rough guide, and compare them with the full peer group.
- **Correlation.** Links between measures show which ones move together across landlords. They do not show cause.
- **Coverage.** The tool covers the 12 tenant perception measures for landlords in the Regulator's published data. It does not cover the management measures.

**How we ask you to use it**

1. Choose a fair peer group before you look at the scores.
2. Check that a difference is larger than the margin of error.
3. Verify what you see against your own evidence: performance reporting, complaints, transactional surveys and what tenants and staff tell you.
4. Visit, ask and listen before you decide. Build your plan on that work, informed by the data.
5. Do not use these results on their own to set strategy, to judge individuals or teams, or to criticise another landlord in public.

If you think a figure is wrong, tell us. Please never include personal or resident details.

---

## Data Insights Disclaimer

**Important Notice Regarding Analytics and Insights:**

The data, analytics, rankings, and insights provided by HAILIE TSM Insights Engine are intended for informational purposes only and should not be construed as professional advice, recommendations, or endorsements.

**Limitation of Liability:**
- The insights and analytics presented are derived from publicly available TSM (Tenant Satisfaction Measures) data and are subject to the accuracy and completeness of the source data.
- HAILIE TSM Insights Engine, its operators, and affiliates make no warranties, express or implied, regarding the accuracy, reliability, completeness, or suitability of the insights for any particular purpose.
- We are not responsible for any decisions made or actions taken based on the information provided through this platform.
- Rankings, trends, and comparative analyses are statistical interpretations and should be considered alongside other relevant factors and professional judgment.
- Past performance indicators and historical trends do not guarantee future results or outcomes.

**Use at Your Own Risk:**
Users acknowledge that reliance on any insights, data, or analytics provided by this platform is at their own risk. We disclaim all liability for any direct, indirect, incidental, consequential, or special damages arising from the use of or inability to use the insights provided.

**Not Professional Advice:**
The information provided does not constitute legal, financial, regulatory, or professional advice. Users should consult with appropriate qualified professionals before making decisions based on the data presented.

---

## Changes to This Policy

We may update this Privacy Policy from time to time. Any changes will be posted on this page with an updated revision date.

---

## Contact Us

If you have questions or concerns about this Privacy Policy or our data practices, please contact the HAILIE TSM Insights team.

---

""")

st.markdown("---")
st.caption("HAILIE TSM Insights Engine | Privacy and Use Policy")

if st.button("← Back to Dashboard"):
    st.switch_page("app.py")
