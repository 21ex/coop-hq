mkdir -p feeds && cd feeds
for p in simplify=SimplifyJobs/Summer2027-Internships negarprh=negarprh/Canadian-Tech-Internships-2027 whoshiring=whoshiringtech/Canada-Tech-Internships-2027 bobwill=Bobwillrule/Canadian-Internship-List iship=AbhirajTiwari12/iship-scan; do rm -rf ${p%%=*}; timeout 120 git clone -q --depth 1 https://github.com/${p#*=} ${p%%=*} || echo "FAILED ${p#*=}"; done
