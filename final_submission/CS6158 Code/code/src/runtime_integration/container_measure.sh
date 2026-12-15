#!/usr/bin/env bash
# Run one prepared Valg configuration inside the official artifact container.
set -euo pipefail
export PATH="/home/Valg/apache-maven/bin:/usr/lib/jvm/java-8-openjdk/bin:/home/Valg/aspectj-1.9.7/bin:${PATH}"

if [[ $# -ne 9 ]]; then
  echo "usage: container_measure.sh PROJECT REPOSITORY REVISION MODE CONFIG_ID REPEAT POLICY OUTPUT_ROOT WORKLOAD"
  exit 2
fi

project="$1"; repository="$2"; revision="$3"; mode="$4"; config_id="$5"
repeat="$6"; policy="$7"; output_root="$8"; workload="$9"
scripts=/home/Valg/Valg/scripts
workspace="${scripts}/experiment-workspaces/${project}"
measurement=java
if [[ "${mode}" == *_t ]]; then measurement=trace; fi
output="${output_root}/${project}/${config_id}/${measurement}-r${repeat}"
extension="${scripts}/../extensions/javamop-extension-1.0.jar"
mkdir -p "${workspace}"
rm -rf "${output}"
mkdir -p "${output}"

if [[ ! -d "${workspace}/project/.git" ]]; then
  git clone "https://github.com/${repository}" "${workspace}/project" >"${workspace}/clone.log" 2>&1
  git -C "${workspace}/project" checkout "${revision}" >>"${workspace}/clone.log" 2>&1
fi
current_revision=$(git -C "${workspace}/project" rev-parse HEAD)
if [[ "${current_revision}" != "${revision}" ]]; then
  git -C "${workspace}/project" checkout "${revision}" >>"${workspace}/clone.log" 2>&1
  rm -f "${workspace}/prepared"
fi
mkdir -p "${workspace}/repo"
if [[ ! -f "${workspace}/prepared" ]]; then
  (cd "${workspace}/project" && mvn test-compile \
    -Dmaven.repo.local="${workspace}/repo" -Dsurefire.exitTimeout=86400 \
    -Dmaven.ext.class.path="${extension}") >"${workspace}/compile.log" 2>&1
  (cd "${workspace}/project" && ADD_AGENT=0 mvn surefire:test \
    -Dmaven.repo.local="${workspace}/repo" -Dsurefire.exitTimeout=86400 \
    -Dmaven.ext.class.path="${extension}") >"${workspace}/warmup.log" 2>&1
  touch "${workspace}/prepared"
fi

trace=false; no_rv=false
case "${mode}" in
  no_rv) agent="${scripts}/valgj-policy-agent.jar"; no_rv=true ;;
  full_j|selected_j) agent="${scripts}/valgj-policy-agent.jar" ;;
  valg_j) agent="${scripts}/valgj-agent.jar"; policy="" ;;
  full_t|selected_t) agent="${scripts}/valgt-policy-agent.jar"; trace=true ;;
  valg_t) agent="${scripts}/valgt-agent.jar"; policy=""; trace=true ;;
  *) echo "unknown mode: ${mode}"; exit 2 ;;
esac

mvn -q -Dmaven.repo.local="${workspace}/repo" install:install-file \
  -Dfile="${agent}" -DgroupId=javamop-agent -DartifactId=javamop-agent \
  -Dversion=1.0 -Dpackaging=jar >"${output}/agent-install.log" 2>&1
rm -f "${workspace}/project/violation-counts"

# The local Docker VM exposes about 3.8 GiB.  A finite heap cap prevents the
# host OOM killer from terminating TraceMOP without a usable diagnostic.
export MAVEN_OPTS="-Xmx2500m -XX:-UseGCOverheadLimit"
export RVMLOGGINGLEVEL=UNIQUE TRACE_HEAP=2500m
unset VALG_SELECTION_FILE VALG_SELECTION_LOG COLLECT_TRACES COLLECT_MONITORS TRACEDB_PATH TRACEDB_RANDOM ADD_AGENT
if [[ "${no_rv}" == true ]]; then export ADD_AGENT=0; fi
if [[ -n "${policy}" ]]; then
  export VALG_SELECTION_FILE="${policy}"
  export VALG_SELECTION_LOG="${output}/selection-decisions.tsv"
fi
if [[ "${trace}" == true ]]; then
  export COLLECT_TRACES=1 COLLECT_MONITORS=1 TRACEDB_RANDOM=1
  # ``compact`` preserves repeated-event multiplicities (xN in the exported
  # trace) while using much less heap.  Keep the artifact's trie as the
  # default, but allow a documented local-hardware override for workloads that
  # otherwise spend nearly all time in full GC.
  export TRACEMOP_DB="${TRACE_DB_MODE:-trie}"
  export TRACEDB_CONFIG_PATH="${scripts}/.trace-db.config"
  printf 'db=memory\ndumpDB=false\n' >"${TRACEDB_CONFIG_PATH}"
  export TRACEDB_PATH="${output}/all-traces"
  mkdir -p "${TRACEDB_PATH}"
fi

start_ms=$(date +%s%3N)
maven_extra=()
if [[ "${workload}" == tests:* ]]; then
  maven_extra+=("-Dtest=${workload#tests:}")
fi
if [[ "${trace}" == true ]]; then
  # TraceDB retains all traces until JVM shutdown.  A single fork exceeds the
  # 3.8 GiB Docker VM for selective policies on javadbf.  One fork per test
  # class preserves the exact test workload and trace union while bounding
  # peak memory; trace-mode time is not used for end-to-end comparisons.
  maven_extra+=("-DreuseForks=false")
fi
(
  cd "${workspace}/project"
  mvn surefire:test -Dmaven.repo.local="${workspace}/repo" \
    -Dsurefire.exitTimeout=86400 -Dmaven.ext.class.path="${extension}" "${maven_extra[@]}"
) >"${output}/console.log" 2>&1 &
pid=$!
: >"${output}/process-tree-rss-bytes.log"
while kill -0 "${pid}" 2>/dev/null; do
  python3 "${scripts}/process_tree_rss.py" "${pid}" >>"${output}/process-tree-rss-bytes.log" || true
  sleep 0.10
done
set +e; wait "${pid}"; status=$?; set -e
end_ms=$(date +%s%3N)
echo "$((end_ms-start_ms))" >"${output}/wall-milliseconds.txt"
awk 'BEGIN {max=0} $1+0>max {max=$1+0} END {printf "%.0f\n", max}' \
  "${output}/process-tree-rss-bytes.log" >"${output}/peak-rss-bytes.txt"
echo "${status}" >"${output}/exit-status.txt"
echo "${workload}" >"${output}/workload.txt"
if [[ -f "${workspace}/project/violation-counts" ]]; then
  cp "${workspace}/project/violation-counts" "${output}/violation-counts"
fi
if [[ ${status} -ne 0 ]]; then exit "${status}"; fi
