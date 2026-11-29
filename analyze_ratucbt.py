from loguru import logger
logger.remove()
from androguard.core.apk import APK
import xml.etree.ElementTree as ET

path = "/home/user/Examcbt/RatuCBT Examb.apk"
a = APK(path)

print("=== IDENTITAS ===")
print("package        :", a.get_package())
print("versionName    :", a.get_androidversion_name())
print("versionCode    :", a.get_androidversion_code())
print("minSdk         :", a.get_min_sdk_version())
print("targetSdk      :", a.get_target_sdk_version())
print("maxSdk         :", a.get_max_sdk_version())
print("main activity  :", a.get_main_activity())

print("\n=== PERMISSIONS ===")
for p in sorted(set(a.get_permissions())):
    print(" -", p)

def exp(name, kind):
    try:
        return str(a.is_exported(name, kind))
    except Exception:
        return "?"

print("\n=== COMPONENTS ===")
print("-- activities (%d) --" % len(a.get_activities()))
for c in a.get_activities():
    print("   ", c, "exported=" + exp(c, 'activity'))
print("-- services (%d) --" % len(a.get_services()))
for c in a.get_services():
    print("   ", c, "exported=" + exp(c, 'service'))
print("-- receivers (%d) --" % len(a.get_receivers()))
for c in a.get_receivers():
    print("   ", c, "exported=" + exp(c, 'receiver'))
print("-- providers (%d) --" % len(a.get_providers()))
for c in a.get_providers():
    print("   ", c, "exported=" + exp(c, 'provider'))

print("\n=== ASSETS ===")
allfiles = a.get_files()
assets = [x for x in allfiles if x.startswith("assets/")]
audio = [x for x in assets if x.lower().endswith(('.mp3','.wav','.ogg','.opus','.m4a'))]
for x in assets[:120]:
    mark = "  <== AUDIO" if x in audio else ""
    print("   ", x, mark)
if len(assets) > 120:
    print("   ... (%d total assets)" % len(assets))

print("\n=== NATIVE LIBS ===")
try:
    print("   ", a.get_libraries())
except Exception as e:
    print("   (n/a)", e)

print("\n=== MANIFEST XML (tag + attrs) ===")
try:
    m = a.get_android_manifest_xml()
    for el in m.iter():
        tag = el.tag.split('}')[-1]
        if el.attrib:
            attrs = " ".join("%s=%s" % (k.split('}')[-1], v) for k, v in el.attrib.items())
            print("  <%s %s/>" % (tag, attrs))
        else:
            print("  <%s/>" % tag)
except Exception as e:
    print("   manifest parse error:", e)
