/*  citations.pl -- where each rule comes from, in plain English
    Owner: Chris

    rule_info(Rule, Category, Citation, Text)
      Category  the identifier category, by its letter in 164.514(b)(2)(i)
      Text      our own short paraphrase of the regulation. The LLM is only
                allowed to state what is in this text and the trace, so keep
                each one accurate and self-contained.
*/

rule_info(hipaa_names, 'A: names', '45 CFR 164.514(b)(2)(i)(A)',
    'Names of the patient and of relatives, employers or household members must be removed.').
rule_info(hipaa_geo, 'B: geography', '45 CFR 164.514(b)(2)(i)(B)',
    'Geographic units smaller than a state, such as street address, city, county and precinct, must be removed.').
rule_info(hipaa_zip3, 'B: geography', '45 CFR 164.514(b)(2)(i)(B)',
    'A ZIP code may keep only its first three digits, and only if all ZIP codes sharing those three digits cover more than 20,000 people; otherwise the three digits become 000.').
rule_info(hipaa_dates, 'C: dates and ages', '45 CFR 164.514(b)(2)(i)(C)',
    'Every part of a date tied to the patient except the year, such as birth, admission, discharge and death dates, must be removed.').
rule_info(hipaa_age_90, 'C: dates and ages', '45 CFR 164.514(b)(2)(i)(C)',
    'Ages over 89, and any date element that would reveal such an age (including the birth year), must be grouped into a single category of 90 or older.').
rule_info(hipaa_phone, 'D: phone numbers', '45 CFR 164.514(b)(2)(i)(D)',
    'Telephone numbers must be removed.').
rule_info(hipaa_fax, 'E: fax numbers', '45 CFR 164.514(b)(2)(i)(E)',
    'Fax numbers must be removed.').
rule_info(hipaa_email, 'F: email addresses', '45 CFR 164.514(b)(2)(i)(F)',
    'Email addresses must be removed.').
rule_info(hipaa_ssn, 'G: Social Security numbers', '45 CFR 164.514(b)(2)(i)(G)',
    'Social Security numbers must be removed.').
rule_info(hipaa_mrn, 'H: medical record numbers', '45 CFR 164.514(b)(2)(i)(H)',
    'Medical record numbers must be removed.').
rule_info(hipaa_url, 'N: web addresses', '45 CFR 164.514(b)(2)(i)(N)',
    'Web addresses (URLs) must be removed.').
rule_info(hipaa_other_id, 'R: other unique identifiers', '45 CFR 164.514(b)(2)(i)(R)',
    'Any other unique identifying number, characteristic or code must be removed.').
