import difflib, sys
src = "C:/ECCO/workstreams/_tmp/iso/h2/src/home-assistant/packages/ecco_pro.yaml"
t = open(src, encoding="utf-8", newline="").read()
lines = t.split("\n")
out = []
n_drop = n_store = 0
i = 0
for i, ln in enumerate(lines):
    if ln.strip() == "device_class: energy":
        # the owning sensor is the nearest earlier '- name:' line
        j = i
        while j >= 0 and not lines[j].lstrip().startswith("- name:"):
            j -= 1
        name = lines[j].split("name:", 1)[1].strip()
        nxt = "\n".join(lines[i:i + 3])
        assert "state_class: measurement" in nxt, (name, nxt)
        if name == "ECCO Battery Energy Estimate":
            out.append(ln.replace("device_class: energy", "device_class: energy_storage"))
            n_store += 1
        else:
            n_drop += 1
        continue
    out.append(ln)
new = "\n".join(out)
d = difflib.unified_diff(t.splitlines(True), new.splitlines(True), "a/home-assistant/packages/ecco_pro.yaml", "b/home-assistant/packages/ecco_pro.yaml", n=2)
dst = "C:/ECCO/offline/evidence/gentle-commissioning-p0-20261211/p04/build/iso/h2_patches/HA-ISO-02_state_class_energy.patch"
open(dst, "w", encoding="utf-8", newline="\n").write("".join(d))
open("C:/ECCO/workstreams/_tmp/iso/h2/ecco_pro_patched.yaml", "w", encoding="utf-8", newline="").write(new)
print("dropped", n_drop, "energy_storage", n_store, "patch bytes", len(open(dst, encoding="utf-8").read()))
