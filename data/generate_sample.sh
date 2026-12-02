#!/usr/bin/env bash
# Generate the reproducible Synthea sample used for development.
#
#   bash data/generate_sample.sh            # 900 California + 100 Wyoming patients
#   CA_PATIENTS=50 WY_PATIENTS=10 bash data/generate_sample.sh   # quick run
#
# Needs Java 17+. Same Synthea version + same seeds + same dates = same patients
# on every teammate's machine, so nobody has to pass the 21 GB download around.
# Wyoming is included because several of its 3-digit ZIP areas are on HHS's
# restricted list, so the "replace with 000" rule fires on generated data too.
set -euo pipefail
cd "$(dirname "$0")"

SYNTHEA_VERSION=v4.0.0
JAR="synthea-${SYNTHEA_VERSION}.jar"
URL="https://github.com/synthetichealth/synthea/releases/download/${SYNTHEA_VERSION}/synthea-with-dependencies.jar"
[ -f "$JAR" ] || curl -fL -o "$JAR" "$URL"

COMMON=(
  -r 20261101 -e 20261101                    # fixed "today", so ages never drift
  --exporter.ccda.export=true                # C-CDA XML, the format we parse
  --exporter.fhir.export=false
  --exporter.hospital.fhir.export=false
  --exporter.practitioner.fhir.export=false
  --exporter.years_of_history=2              # keeps files ~100-300 KB instead of MBs
)

# UTF-8 so names like "Víctor" can become file names on every OS
export LC_ALL=C.UTF-8 LANG=C.UTF-8
JAVA=(java -Dfile.encoding=UTF-8 -Dsun.jnu.encoding=UTF-8 -jar "$JAR")

rm -rf raw/california raw/wyoming
"${JAVA[@]}" -s 583 -cs 583 -p "${CA_PATIENTS:-900}" --exporter.baseDirectory=raw/california "${COMMON[@]}" California
"${JAVA[@]}" -s 584 -cs 584 -p "${WY_PATIENTS:-100}" --exporter.baseDirectory=raw/wyoming "${COMMON[@]}" Wyoming

echo "C-CDA files written: $(find raw -name '*.xml' -path '*ccda*' | wc -l)"
