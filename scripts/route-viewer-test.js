// Run the self-contained viewer without browser APIs beyond its controls.
const fs = require("node:fs");
const vm = require("node:vm");
const file = process.argv[2] || "results/route/case.html";
const script = fs.readFileSync(file, "utf8").split("<script>")[1].split("</script>")[0];
const element = () => ({append(){},replaceChildren(){},setAttribute(){}});
const controls = {};
const document = {getElementById:i=>controls[i]??=element(),createElement:element};
vm.runInNewContext(script + `
let total = 0;
for (const tab of [0,1]) {
    select(tab);
    for (idx = 0; idx < (mode ? changes : cases).length; idx++) {
        for (let j = 0; j < (mode ? 3 : 5); j++) {
            start(j);
            if (mode && j === 2 && proof.fail) throw Error("Lost contextual repair");
            if (!mode && j === 4 && proof.fail) throw Error("Fixed 24 refuted");
            for (const _ of proof.fail) $("next").onclick();
            if (path !== proof.fail) throw Error("Witness replay failed");
            total++;
        }
    }
}
if (total !== 78) throw Error("Missing viewer cases");
console.log(total, "viewer checks passed");
`, {document,console});
