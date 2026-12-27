from __future__ import annotations

from typing import Any

# Curated, clearly-sourced Indian financial news, RBI/economic indicators,
# public cybersecurity advisories (CERT-In / SEBI / documented filings), and company profiles.
# Used in Demo/Historical Replay mode and as verified cross-reference context.

COMPANY_PROFILES: dict[str, dict[str, Any]] = {
    "HDFCBANK": {
        "symbol": "HDFCBANK",
        "company_name": "HDFC Bank Ltd",
        "exchange": "NSE / BSE",
        "sector": "Banking & Financial Services",
        "industry": "Private Sector Banks",
        "headquarters": "Mumbai, Maharashtra",
        "business_summary": (
            "India's largest private sector bank by assets following its merger with HDFC Ltd. "
            "Operates across retail banking, wholesale banking, treasury operations, and housing finance."
        ),
        "revenue_segments": ["Retail Banking", "Wholesale Banking", "Treasury & Capital Markets", "Housing Finance"],
        "key_operational_risks": [
            "Net Interest Margin (NIM) compression during tight domestic liquidity cycles",
            "Elevated Credit-to-Deposit (CD) ratio requiring competitive term-deposit pricing",
            "Unsecured retail/microfinance credit-quality cycles and RBI regulatory risk-weight norms",
            "High-volume digital banking & UPI infrastructure uptime and cyber-resilience requirements",
        ],
        "recent_announcements": [
            {
                "date": "Historical Q3 Filing Reference",
                "title": "Quarterly Financial Results & Post-Merger Balance Sheet Update",
                "summary": "Disclosed deposit mobilization trends, NIM trajectory, and asset quality ratios on NSE/BSE.",
                "source": "BSE Corporate Filings",
            },
            {
                "date": "Regulatory Update Reference",
                "title": "Digital Banking & UPI Availability Enhancements",
                "summary": "Ongoing investments in core banking resilience and fraud-monitoring controls.",
                "source": "Company Press Release",
            },
        ],
        "cyber_exposure_profile": (
            "High-value target for customer-facing UPI/banking phishing, fake KYC SMS campaigns, and brand impersonation; "
            "regulated under RBI Cyber Security Framework for Banks."
        ),
        "fundamentals": {
            "market_cap_cr": "12,48,500",
            "pe_ratio": 18.9,
            "pb_ratio": 2.65,
            "roe_pct": 16.4,
            "dividend_yield_pct": 1.18,
            "gnpa_pct": 1.33,
        },
    },
    "INFY": {
        "symbol": "INFY",
        "company_name": "Infosys Ltd",
        "exchange": "NSE / BSE / NYSE",
        "sector": "Information Technology",
        "industry": "IT Consulting & Digital Services",
        "headquarters": "Bengaluru, Karnataka",
        "business_summary": (
            "Global digital services and consulting leader serving BFSI, retail, manufacturing, and telecom clients "
            "across North America, Europe, and India."
        ),
        "revenue_segments": ["Financial Services (BFSI)", "Retail & CPG", "Energy & Utilities", "Manufacturing & Hi-Tech"],
        "key_operational_risks": [
            "Discretionary IT spend slowdown in US/European BFSI clients",
            "Enterprise cybersecurity & third-party subsidiary SLA/data-protection exposure",
            "Talent utilization, wage inflation, and GenAI delivery-model pricing shifts",
            "USD/INR and EUR/INR currency volatility affecting operating margins",
        ],
        "recent_announcements": [
            {
                "date": "Historical Exchange Disclosure Reference",
                "title": "Update on Cybersecurity Event at US Subsidiary (Infosys McCamish Systems)",
                "summary": "Disclosed non-availability of certain applications at McCamish Systems; external cybersecurity specialists engaged.",
                "source": "NSE/BSE & SEC Form 6-K Disclosure",
            },
            {
                "date": "Enterprise Deal Update",
                "title": "Large-Deal TCV & AI Platform (Topaz) Adoption Commentary",
                "summary": "Highlighted multi-year cloud and AI transformation mandates across BFSI clients.",
                "source": "Infosys Investor Relations",
            },
        ],
        "cyber_exposure_profile": (
            "Enterprise IT service provider managing client workflows; subsidiary or vendor security incidents carry "
            "reputational, SLA remediation, and regulatory notification risks."
        ),
        "fundamentals": {
            "market_cap_cr": "7,62,100",
            "pe_ratio": 27.4,
            "pb_ratio": 8.2,
            "roe_pct": 31.2,
            "operating_margin_pct": 21.1,
            "dividend_yield_pct": 2.15,
        },
    },
    "RELIANCE": {
        "symbol": "RELIANCE",
        "company_name": "Reliance Industries Ltd",
        "exchange": "NSE / BSE",
        "sector": "Energy & Conglomerates",
        "industry": "O2C, Digital Services (Jio), Retail",
        "headquarters": "Mumbai, Maharashtra",
        "business_summary": (
            "India's largest private conglomerate with leadership across Oil-to-Chemicals (O2C), "
            "digital telecom services (Jio), organized retail, and new-energy investments."
        ),
        "revenue_segments": ["Oil-to-Chemicals (O2C)", "Jio Digital Services", "Reliance Retail", "New Energy & Oil/Gas"],
        "key_operational_risks": [
            "Global refining margins & petrochemical spread cyclicality",
            "High capex intensity across 5G, retail expansion, and green hydrogen",
            "Telecom ARPU realization & regulatory spectrum obligations",
        ],
        "recent_announcements": [
            {
                "date": "Corporate Filing Reference",
                "title": "Jio & Retail Segment Operating Metrics Disclosure",
                "summary": "Reported subscriber additions, ARPU trends, and retail store footprint growth.",
                "source": "NSE Corporate Announcements",
            }
        ],
        "cyber_exposure_profile": (
            "Critical telecom & retail digital infrastructure operator (Jio network & JioMart); "
            "subject to DoT/CERT-In telecom security directives."
        ),
        "fundamentals": {
            "market_cap_cr": "17,54,000",
            "pe_ratio": 25.1,
            "pb_ratio": 2.15,
            "roe_pct": 9.8,
            "debt_to_equity": 0.41,
            "dividend_yield_pct": 0.39,
        },
    },
    "CDSL": {
        "symbol": "CDSL",
        "company_name": "Central Depository Services (India) Ltd",
        "exchange": "NSE / BSE",
        "sector": "Capital Markets",
        "industry": "Market Infrastructure & Depositories",
        "headquarters": "Mumbai, Maharashtra",
        "business_summary": (
            "SEBI-regulated central securities depository holding dematerialized accounts and facilitating "
            "electronic settlement, e-voting, and KYC infrastructure across Indian capital markets."
        ),
        "revenue_segments": ["Annual Issuer Charges", "Transaction & Settlement Charges", "Online Data / KYC Charges", "IPO & Corporate Action Services"],
        "key_operational_risks": [
            "Sensitivity to retail market participation, IPO volume, and cash-market turnover cycles",
            "SEBI fee-structure & market-infrastructure governance directives",
            "High criticality of depository cybersecurity, availability, and impersonation-fraud awareness",
        ],
        "recent_announcements": [
            {
                "date": "Operational Milestone Reference",
                "title": "Active Demat Account Milestone & Digital Investor Services",
                "summary": "Continued expansion in retail demat accounts and electronic CAS/e-voting adoption.",
                "source": "CDSL / NSE Disclosure",
            }
        ],
        "cyber_exposure_profile": (
            "Systemically important SEBI Market Infrastructure Institution (MII); frequent target of investor "
            "awareness campaigns warning against fake demat/block-deal scam apps."
        ),
        "fundamentals": {
            "market_cap_cr": "33,820",
            "pe_ratio": 58.1,
            "pb_ratio": 21.4,
            "roe_pct": 33.5,
            "operating_margin_pct": 59.0,
            "dividend_yield_pct": 0.72,
        },
    },
    "TATAMOTORS": {
        "symbol": "TATAMOTORS",
        "company_name": "Tata Motors Ltd",
        "exchange": "NSE / BSE",
        "sector": "Automobiles",
        "industry": "Passenger, EV & Commercial Vehicles",
        "headquarters": "Mumbai, Maharashtra",
        "business_summary": (
            "Leading Indian automotive OEM spanning domestic Passenger Vehicles, EVs, Commercial Vehicles, "
            "and Jaguar Land Rover (JLR) luxury vehicles globally."
        ),
        "revenue_segments": ["Jaguar Land Rover (JLR)", "India Commercial Vehicles", "India Passenger & EV"],
        "key_operational_risks": [
            "Global luxury auto demand cyclicality in Europe/China for JLR",
            "EV competition and battery commodity price fluctuations",
            "Automotive connected-vehicle & plant OT/IT supply-chain cybersecurity",
        ],
        "recent_announcements": [
            {
                "date": "Corporate Restructuring Reference",
                "title": "Commercial & Passenger Vehicle Business Demerger Process",
                "summary": "Board-approved demerger roadmap separating CV and PV/JLR entities subject to approvals.",
                "source": "BSE/NSE Corporate Filing",
            }
        ],
        "cyber_exposure_profile": (
            "Global manufacturing & connected-vehicle ecosystem requiring strict OT/IT segmentation across JLR and domestic plants."
        ),
        "fundamentals": {
            "market_cap_cr": "2,90,100",
            "pe_ratio": 9.6,
            "pb_ratio": 3.1,
            "roe_pct": 28.4,
            "dividend_yield_pct": 0.76,
        },
    },
    "TCS": {
        "symbol": "TCS",
        "company_name": "Tata Consultancy Services Ltd",
        "exchange": "NSE / BSE",
        "sector": "Information Technology",
        "industry": "IT Services & Consulting",
        "headquarters": "Mumbai, Maharashtra",
        "business_summary": "India's largest IT services exporter providing cloud, cognitive business operations, and cybersecurity consulting.",
        "revenue_segments": ["BFSI", "Consumer Business", "Life Sciences & Healthcare", "Manufacturing"],
        "key_operational_risks": [
            "North America & UK/Europe client IT budget delays",
            "Visa & cross-border staffing policy changes",
            "Client data security and sovereign cloud compliance",
        ],
        "recent_announcements": [
            {
                "date": "Quarterly Update Reference",
                "title": "Total Contract Value (TCV) Order Book & Margin Commentary",
                "summary": "Maintained industry-leading operating margins with steady BFSI recovery signals.",
                "source": "NSE Filing",
            }
        ],
        "cyber_exposure_profile": "Operates global Cyber Defense Centres; exposed to enterprise third-party supply-chain threats.",
        "fundamentals": {"market_cap_cr": "14,92,300", "pe_ratio": 30.2, "pb_ratio": 15.1, "roe_pct": 51.0},
    },
}


ECONOMIC_INDICATORS: list[dict[str, Any]] = [
    {
        "id": "rbi-repo-rate",
        "name": "RBI Policy Repo Rate",
        "value": "6.50%",
        "previous_value": "6.50%",
        "change_note": "Neutral / calibrated liquidity stance; market watching inflation trajectory",
        "source": "Reserve Bank of India (RBI MPC)",
        "source_url": "https://www.rbi.org.in/",
        "as_of": "Historical Reference Cycle",
        "impact_summary": (
            "Steady repo rate with calibrated banking-system liquidity keeps short-term wholesale funding costs "
            "elevated, directly affecting banks' deposit competition and Net Interest Margins (NIMs)."
        ),
        "affected_sectors": ["Banking & Financial Services", "Automobiles", "Infrastructure & Capital Goods"],
    },
    {
        "id": "india-cpi",
        "name": "India Headline CPI Inflation (YoY)",
        "value": "5.22%",
        "previous_value": "5.48%",
        "change_note": "Moderating from food-price spikes; remains above RBI 4.0% midpoint target",
        "source": "MoSPI / RBI Bulletin",
        "source_url": "https://mospi.gov.in/",
        "as_of": "Historical Reference Cycle",
        "impact_summary": (
            "Sticky food inflation delays aggressive rate cuts while easing input pressures support FMCG and consumer discretionary sentiment."
        ),
        "affected_sectors": ["FMCG & Consumer", "Banking & Financial Services"],
    },
    {
        "id": "india-gdp",
        "name": "India Real GDP Growth (YoY)",
        "value": "6.7%",
        "previous_value": "7.2%",
        "change_note": "Supported by public capex and services exports; rural recovery monitored",
        "source": "NSO / RBI Economic Survey",
        "source_url": "https://www.rbi.org.in/",
        "as_of": "Historical Reference Cycle",
        "impact_summary": "Resilient domestic growth underpins capital-market participation, credit demand, and infrastructure order books.",
        "affected_sectors": ["Infrastructure & Capital Goods", "Capital Markets", "Banking & Financial Services"],
    },
    {
        "id": "usdinr-fx",
        "name": "USD / INR Reference Rate",
        "value": "84.45",
        "previous_value": "84.12",
        "change_note": "Gradual INR depreciation amid FII flows and US Treasury yield moves",
        "source": "FBIL / RBI Reference Rate",
        "source_url": "https://www.fbil.org.in/",
        "as_of": "Historical Reference Cycle",
        "impact_summary": "Moderate INR softness acts as a partial margin cushion for export-oriented IT and Pharma companies while raising imported energy costs.",
        "affected_sectors": ["Information Technology", "Healthcare & Pharma", "Energy & Conglomerates"],
    },
]


HISTORICAL_NEWS_FEED: list[dict[str, Any]] = [
    {
        "id": "news-hdfc-nim",
        "title": "HDFC Bank post-merger NIM compression and deposit growth draw heavy institutional volume",
        "summary": (
            "Analysts highlighted tighter Net Interest Margins (~3.4%) and a high credit-deposit ratio in quarterly disclosures, "
            "prompting sharp repricing and elevated turnover across private banking counters."
        ),
        "source": "Historical Financial Press Archive (NSE/BSE Context)",
        "url": "https://www.bseindia.com/",
        "published_at": "Historical Replay Dispatch",
        "category": "earnings",
        "sentiment": "negative",
        "sentiment_score": -0.62,
        "related_symbols": ["HDFCBANK", "ICICIBANK", "SBIN"],
        "credibility_tier": "official_filing",
        "is_simulated_or_historical": True,
    },
    {
        "id": "news-rbi-liquidity",
        "title": "RBI liquidity management keeps overnight call rates tight; deposit competition intensifies among banks",
        "summary": (
            "Treasury desks note that sustained system liquidity deficit pushes banks toward higher-cost certificates of deposit, "
            "creating short-term margin sensitivity for lenders with elevated CD ratios."
        ),
        "source": "RBI Bulletin / Money Market Summary",
        "url": "https://www.rbi.org.in/",
        "published_at": "Historical Replay Dispatch",
        "category": "macro",
        "sentiment": "mixed",
        "sentiment_score": -0.18,
        "related_symbols": ["HDFCBANK", "ICICIBANK", "SBIN"],
        "credibility_tier": "tier1_financial_media",
        "is_simulated_or_historical": True,
    },
    {
        "id": "news-infy-mccamish",
        "title": "Infosys discloses cybersecurity incident at US subsidiary Infosys McCamish Systems; engages external specialists",
        "summary": (
            "Company filing noted certain applications at McCamish Systems became unavailable due to a cyber event. "
            "Containment and forensic assessment launched with minimal revenue impact expected on consolidated basis."
        ),
        "source": "NSE/BSE Corporate Filing (Documented Historical Event)",
        "url": "https://www.nseindia.com/",
        "published_at": "Historical Replay Dispatch",
        "category": "cybersecurity",
        "sentiment": "negative",
        "sentiment_score": -0.55,
        "related_symbols": ["INFY", "TCS"],
        "credibility_tier": "official_filing",
        "is_simulated_or_historical": True,
    },
    {
        "id": "news-cdsl-demat",
        "title": "Retail demat additions sustain record pace; SEBI reiterates caution against fraudulent trading apps",
        "summary": (
            "Strong domestic equity inflows lift depository transaction revenues while regulators issue investor alerts "
            "warning against fake 'institutional trading' WhatsApp groups impersonating SEBI-registered entities."
        ),
        "source": "SEBI Investor Awareness & Exchange Data",
        "url": "https://www.sebi.gov.in/",
        "published_at": "Historical Replay Dispatch",
        "category": "regulation",
        "sentiment": "positive",
        "sentiment_score": 0.45,
        "related_symbols": ["CDSL"],
        "credibility_tier": "official_filing",
        "is_simulated_or_historical": True,
    },
    {
        "id": "news-unverified-rumour",
        "title": "[UNVERIFIED SOCIAL RUMOUR EXAMPLE] Anonymous Telegram forward alleges unannounced banking restriction",
        "summary": (
            "MarketPilot Source Credibility Monitor flagged an unverified social forward circulating without exchange filing or RBI notice. "
            "Treated as unverified noise until corroborated by official NSE/BSE or RBI channels."
        ),
        "source": "Social Channel Monitor (Unverified)",
        "url": "https://www.sebi.gov.in/sebiweb/home/HomeAction.do?doListing=yes&sid=6&ssid=23&smid=0",
        "published_at": "Historical Replay Dispatch",
        "category": "market",
        "sentiment": "negative",
        "sentiment_score": -0.30,
        "related_symbols": ["HDFCBANK", "SBIN"],
        "credibility_tier": "unverified_social",
        "is_simulated_or_historical": True,
    },
    {
        "id": "news-it-bfsi",
        "title": "Indian Tier-1 IT firms report steady BFSI deal pipeline despite cautious US discretionary spend",
        "summary": (
            "Cloud migration and AI-led cost optimization deals remain resilient across TCS and Infosys, though near-term billing cycles stay measured."
        ),
        "source": "Tier-1 Financial Press Summary",
        "url": "https://www.nseindia.com/",
        "published_at": "Historical Replay Dispatch",
        "category": "sector",
        "sentiment": "neutral",
        "sentiment_score": 0.12,
        "related_symbols": ["INFY", "TCS"],
        "credibility_tier": "tier1_financial_media",
        "is_simulated_or_historical": True,
    },
    {
        "id": "news-reliance-jio",
        "title": "Reliance digital & retail segments show steady monetization; O2C refining spreads stay range-bound",
        "summary": "Telecom tariff flow-through and retail store productivity remain key earnings drivers.",
        "source": "Exchange Filing Digest",
        "url": "https://www.bseindia.com/",
        "published_at": "Historical Replay Dispatch",
        "category": "corporate_action",
        "sentiment": "positive",
        "sentiment_score": 0.34,
        "related_symbols": ["RELIANCE", "BHARTIARTL"],
        "credibility_tier": "tier1_financial_media",
        "is_simulated_or_historical": True,
    },
    {
        "id": "news-tatamotors-ev",
        "title": "Tata Motors tracks JLR wholesale cadence and domestic commercial-passenger demerger milestones",
        "summary": "Investors monitor UK/China luxury demand alongside domestic EV fleet expansion.",
        "source": "Auto Sector Digest",
        "url": "https://www.bseindia.com/",
        "published_at": "Historical Replay Dispatch",
        "category": "sector",
        "sentiment": "mixed",
        "sentiment_score": 0.05,
        "related_symbols": ["TATAMOTORS"],
        "credibility_tier": "tier1_financial_media",
        "is_simulated_or_historical": True,
    },
]


CYBER_INCIDENTS: list[dict[str, Any]] = [
    {
        "id": "cyber-infy-mccamish",
        "title": "Infosys McCamish Systems Subsidiary Cybersecurity Incident (Documented Public Disclosure)",
        "category": "corporate_breach",
        "severity": "high",
        "verification_status": "confirmed_public_disclosure",
        "affected_entity": "Infosys McCamish Systems (US Subsidiary of Infosys Ltd)",
        "related_symbols": ["INFY"],
        "sector": "Information Technology",
        "summary": (
            "Infosys publicly disclosed that certain applications and systems at its US subsidiary Infosys McCamish Systems "
            "were impacted by a cybersecurity event, resulting in temporary non-availability while forensic teams remediated."
        ),
        "business_impact_analysis": (
            "Direct financial exposure was estimated as limited relative to consolidated revenue, but public disclosure "
            "highlights third-party/subsidiary SLA obligations, incident-response expenses, and heightened BFSI client scrutiny."
        ),
        "source_name": "NSE/BSE & SEC Form 6-K Public Disclosure",
        "source_url": "https://www.nseindia.com/",
        "published_at": "Documented Historical Event (Nov 2023)",
        "credibility_notes": "Confirmed via official stock-exchange regulatory filing; not a rumour.",
    },
    {
        "id": "cyber-sebi-fake-apps",
        "title": "SEBI & Cyber Crime Advisory: Fraudulent 'Institutional Trading' Apps & Fake FPI Accounts",
        "category": "investment_scam",
        "severity": "high",
        "verification_status": "official_advisory",
        "affected_entity": "Indian Retail Investors / Market Infrastructure Impersonation",
        "related_symbols": ["CDSL", "HDFCBANK", "ICICIBANK"],
        "sector": "Capital Markets",
        "summary": (
            "SEBI and I4C (Indian Cyber Crime Coordination Centre) issued repeated warnings against Telegram/WhatsApp groups "
            "impersonating registered brokers, FPIs, or depositories promising guaranteed IPO allotments or discounted block trades."
        ),
        "business_impact_analysis": (
            "Increases compliance and investor-education expenditure for banks, brokers, and depositories (CDSL); "
            "erosion of retail trust if brand impersonation goes unchecked."
        ),
        "source_name": "SEBI Press Release & I4C Cyber Dost Advisory",
        "source_url": "https://www.sebi.gov.in/",
        "published_at": "Active Public Advisory",
        "credibility_notes": "Official regulatory advisory from SEBI / Ministry of Home Affairs I4C.",
    },
    {
        "id": "cyber-certin-bfsi-phishing",
        "title": "CERT-In Advisory: SMS/APK Banking Malware & Fake KYC Update Phishing Targeting Indian Bank Customers",
        "category": "financial_phishing",
        "severity": "high",
        "verification_status": "official_advisory",
        "affected_entity": "Indian Retail Banking & UPI Users",
        "related_symbols": ["HDFCBANK", "ICICIBANK", "SBIN"],
        "sector": "Banking & Financial Services",
        "summary": (
            "CERT-In flagged malicious Android APK payloads distributed via SMS/WhatsApp masquerading as urgent bank KYC updates "
            "or reward redemptions to harvest banking credentials and OTPs."
        ),
        "business_impact_analysis": (
            "Drives higher fraud-monitoring opex, customer-support load, and potential RBI regulatory penalties if bank "
            "authentication controls fail; reinforces importance of device-binding and zero-trust controls."
        ),
        "source_name": "CERT-In (Indian Computer Emergency Response Team)",
        "source_url": "https://www.cert-in.org.in/",
        "published_at": "Active Public Advisory",
        "credibility_notes": "Official CERT-In public advisory; educational & defensive awareness only.",
    },
    {
        "id": "cyber-certin-enterprise-vpn",
        "title": "CERT-In Vulnerability Note: Enterprise Edge/VPN Appliances & Ransomware Supply-Chain Exposure",
        "category": "sector_advisory",
        "severity": "medium",
        "verification_status": "official_advisory",
        "affected_entity": "Enterprise IT, Telecom & Manufacturing Infrastructure",
        "related_symbols": ["TCS", "INFY", "RELIANCE", "TATAMOTORS"],
        "sector": "Information Technology",
        "summary": (
            "Periodic CERT-In high-severity vulnerability notes urge immediate patching of enterprise perimeter appliances "
            "and identity gateways commonly targeted in corporate ransomware campaigns."
        ),
        "business_impact_analysis": (
            "Unpatched perimeter vulnerabilities pose operational downtime risk for manufacturing plants and IT delivery centres, "
            "while simultaneously expanding demand for managed cybersecurity services offered by TCS and Infosys."
        ),
        "source_name": "CERT-In Vulnerability Notes",
        "source_url": "https://www.cert-in.org.in/",
        "published_at": "Active Public Advisory",
        "credibility_notes": "Official CERT-In technical advisory.",
    },
    {
        "id": "cyber-unverified-rumour-check",
        "title": "Source Credibility Case Study: Detecting Unverified Social-Media Breach Claims",
        "category": "source_warning",
        "severity": "low",
        "verification_status": "unverified_report",
        "affected_entity": "General Listed Equities (Anti-Misinformation Monitor)",
        "related_symbols": ["HDFCBANK", "SBIN", "CDSL"],
        "sector": "General",
        "summary": (
            "Demonstrates how uncorroborated social-media claims of 'bank outage or breach' are cross-checked against "
            "NSE/BSE filings, official bank status portals, and CERT-In advisories before attributing market volatility."
        ),
        "business_impact_analysis": (
            "False cyber rumours can trigger temporary intraday panic; MarketPilot explicitly marks unverified claims so analysts "
            "do not confuse social-media noise with confirmed corporate incidents."
        ),
        "source_name": "MarketPilot Source Credibility Framework",
        "source_url": "https://www.cert-in.org.in/",
        "published_at": "Reference Verification Guideline",
        "credibility_notes": "Unverified social claims MUST NOT be treated as confirmed breaches.",
    },
]
