clear all
set more off
cap mkdir "C:\Users\penni\Documents\BACHELOR'S THESIS\backup"

* 0. country code map
input str2 geo_2 str3 geo_3
"AT"        "AUT"
"BE"        "BEL"
"BG"        "BGR"
"CY"        "CYP"
"CZ"        "CZE"
"DE"        "DEU"
"DK"        "DNK"
"EE"        "EST"
"EL"        "GRC"
"ES"        "ESP"
"FI"        "FIN"
"FR"        "FRA"
"HR"        "HRV"
"HU"        "HUN"
"IE"        "IRL"
"IT"        "ITA"
"LT"        "LTU"
"LU"        "LUX"
"LV"        "LVA"
"MT"        "MLT"
"NL"        "NLD"
"PL"        "POL"
"PT"        "PRT"
"RO"        "ROU"
"SE"        "SWE"
"SI"        "SVN"
"SK"        "SVK"
"EA20"      "EA20"
"EA19"      "EA19"
"EA12"      "EA12"
"EU27_2020" "EU27_2020"
"EU27"      "EU27"
"EU15"      "EU15"
"GB"        "GBR"
"UK"        "GBR"
"NO"        "NOR"
"CH"        "CHE"
"IS"        "ISL"
"US"        "USA"
"JP"        "JPN"
"CA"        "CAN"
"AU"        "AUS"
"NZ"        "NZL"
"TR"        "TUR"
"AL"        "ALB"
"ME"        "MNE"
"MK"        "MKD"
end
duplicates drop geo_2, force
save "C:\Users\penni\Documents\BACHELOR'S THESIS\backup\country_map.dta", replace

* 1a. housing data (Eurostat)
use "C:\Users\penni\Documents\BACHELOR'S THESIS\data\hpi_deflated_clean.dta", clear
rename hpi_deflated hpi_def
keep geo year hpi_def
tempfile hpi_def
save `hpi_def'

use "C:\Users\penni\Documents\BACHELOR'S THESIS\data\hpi_nominal_clean.dta", clear
rename hpi_nominal hpi_nom
keep geo year hpi_nom
tempfile hpi_nom
save `hpi_nom'

* merge nominal & deflated HPI
use `hpi_def', clear
merge 1:1 geo year using `hpi_nom', nogenerate
order geo year hpi_def hpi_nom

encode geo, gen(country_id)
xtset country_id year

gen hpi_growth = 100 * (hpi_def - L.hpi_def) / L.hpi_def
label var hpi_growth "Real House Price Growth (%)"

save "C:\Users\penni\Documents\BACHELOR'S THESIS\backup\clean_hpi.dta", replace

* 1b. convert to ISO3 codes for merge
use "C:\Users\penni\Documents\BACHELOR'S THESIS\backup\clean_hpi.dta", clear
rename geo geo_2
merge m:1 geo_2 using "C:\Users\penni\Documents\BACHELOR'S THESIS\backup\country_map.dta"
keep if _merge == 3
drop _merge
drop geo_2
rename geo_3 geo
save "C:\Users\penni\Documents\BACHELOR'S THESIS\backup\hpi_iso3.dta", replace

* 2. macro data (AMECO)
use "C:\Users\penni\Documents\BACHELOR'S THESIS\data\ameco0_CSV\AMECO_all_long.dta", clear

keep if inlist(code, "OVGD", "PVGD", "ZUTN", "NPTD", "OIGDW", "AVGDGP", "ILN")
keep geo year code value
duplicates drop geo year code, force

reshape wide value, i(geo year) j(code) string

rename valueOVGD gdp_real
rename valuePVGD gdp_deflator
rename valueZUTN unemp_rate
rename valueNPTD population
rename valueOIGDW invest_dwell
rename valueAVGDGP output_gap
rename valueILN long_ir

encode geo, gen(country_id)
xtset country_id year
gen gdp_growth = 100 * (gdp_real - L.gdp_real) / L.gdp_real
label var gdp_growth "Real GDP Growth (%)"

save "C:\Users\penni\Documents\BACHELOR'S THESIS\backup\ameco.dta", replace

* 3. merge HPI with macro data (ISO3)
use "C:\Users\penni\Documents\BACHELOR'S THESIS\backup\hpi_iso3.dta", clear
merge 1:1 geo year using "C:\Users\penni\Documents\BACHELOR'S THESIS\backup\ameco.dta"
tab _merge
keep if _merge == 3
drop _merge
drop if missing(gdp_real, hpi_def)
save "C:\Users\penni\Documents\BACHELOR'S THESIS\backup\final_panels.dta", replace

* 4. basic panel analysis (sanity check)
use "C:\Users\penni\Documents\BACHELOR'S THESIS\backup\final_panels.dta", clear
xtset country_id year
xtreg gdp_growth hpi_growth output_gap long_ir, fe cluster(country_id)

* 5. housing supply elasticity proxy (rescaled + log + winsorized)
* invest per 1000 people to make scale sensible
gen invest_pc = invest_dwell / (population/1000)    
label var invest_pc "Investment in dwellings per 1k population"

* 1) original-style 
gen elasticity_proxy = invest_pc / (abs(hpi_growth) + 1)
label var elasticity_proxy "Elasticity proxy (invest_pc / (|hpi_growth|+1))"

* 2) log-difference style 
gen elasticity_log = ln(invest_pc + 0.01) - ln(abs(hpi_growth) + 1)
label var elasticity_log "Log elasticity proxy"

* 3) winsorize elasticity_proxy at 1st/99th percentiles
sum elasticity_proxy, detail
quietly su elasticity_proxy, detail
local p1 = r(p1)
local p99 = r(p99)
gen elasticity_w = elasticity_proxy
replace elasticity_w = `p1' if elasticity_w < `p1'
replace elasticity_w = `p99' if elasticity_w > `p99'
label var elasticity_w "Winsorized elasticity proxy (1/99%)"
local proxy = "elasticity_w"

* 6. identify booms and busts (country-specific deciles robustly)
gen hpi_quant = .
levelsof country_id, local(cn)
foreach c of local cn {
    quietly xtile q = hpi_growth if country_id==`c', n(10)
    replace hpi_quant = q if country_id==`c'
    drop q
}
label var hpi_quant "Country-specific HPI decile (1..10)"

gen boom = (hpi_quant >= 9)
gen bust = (hpi_quant <= 2)
label var boom "Housing Boom (top 20%)"
label var bust "Housing Bust (bottom 20%)"

* 7. recession severity metrics
gen unem_change = unemp_rate - L.unemp_rate
label var unem_change "Δ Unemployment Rate"

gen gdp_drop = cond(gdp_growth < 0, abs(gdp_growth), 0)
label var gdp_drop "GDP Drop (if negative growth)"

* 8. panel regressions (FE + quantiles)
xtreg gdp_growth bust##c.`proxy' hpi_growth output_gap long_ir i.year, fe cluster(country_id)
estimates store FE1

qreg gdp_growth bust `proxy', quantile(0.1)
estimates store Q10

qreg gdp_growth bust `proxy', quantile(0.5)
estimates store Q50

qreg gdp_growth bust `proxy', quantile(0.9)
estimates store Q90

xtreg gdp_growth bust##c.elasticity_log hpi_growth output_gap long_ir i.year, fe cluster(country_id)
estimates store FE_logproxy

save "C:\Users\penni\Documents\BACHELOR'S THESIS\backup\finale.dta", replace

* 9. output regression table & CSV
cap which outreg2
if _rc {
    ssc install outreg2, replace
}

outreg2 [FE1 Q10 Q50 Q90] using "C:\Users\penni\Documents\BACHELOR'S THESIS\results\regressions.doc", replace ///
    ctitle("Boom-Bust and Elasticity Effects") bdec(3) tdec(3)

export delimited "C:\Users\penni\Documents\BACHELOR'S THESIS\backup\finale.csv", replace