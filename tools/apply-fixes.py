#!/usr/bin/env python3
# Apply Billumia recovery fixes to TWRP source tree (run in twrp/ root).
import pathlib, sys
root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else '.')
rec = root / 'bootable/recovery'

# 1. Kolkata timezone default (was CST6CDT in data.cpp)
p = rec / 'data.cpp'; s = p.read_text()
assert 'CST6CDT' in s
s = s.replace('"CST6CDT,M3.2.0,M11.1.0"', '"IST-5:30"')
s = s.replace('"CST6;CDT,M3.2.0,M11.1.0"', '"IST-5:30"')
s = s.replace('mPersist.SetValue(TW_TIME_ZONE_GUIDST, "1");',
              'mPersist.SetValue(TW_TIME_ZONE_GUIDST, "0");')
p.write_text(s); print('timezone IST-5:30 OK')

# 2. Factory reset yes-type (portrait theme)
p = rec / 'gui/theme/common/portrait.xml'; s = p.read_text()
old = """\t\t\t<slider>
\t\t\t\t<text>{@swipe_factory_reset=Swipe to Factory Reset}</text>
\t\t\t\t<actions>
\t\t\t\t\t<action function="set">tw_back=wipe</action>
\t\t\t\t\t<action function="set">tw_action=wipe</action>
\t\t\t\t\t<action function="set">tw_action_param=data</action>
\t\t\t\t\t<action function="set">tw_action_text1={@factory_resetting=Factory Reset...}</action>
\t\t\t\t\t<action function="set">tw_complete_text1={@factory_reset_complete=Factory Reset Complete}</action>
\t\t\t\t\t<action function="page">action_page</action>
\t\t\t\t</actions>
\t\t\t</slider>"""
new = """\t\t\t<slider>
\t\t\t\t<text>{@swipe_factory_reset=Swipe to Factory Reset}</text>
\t\t\t\t<actions>
\t\t\t\t\t<action function="set">tw_confirm_factory=</action>
\t\t\t\t\t<action function="page">factoryreset_yes</action>
\t\t\t\t</actions>
\t\t\t</slider>"""
assert old in s, 'factory slider not found'
s = s.replace(old, new)
anchor = '\t\t<page name="formatdata">'
yespage = open(pathlib.Path(__file__).with_name('factory_yes_page.xml')).read()
assert anchor in s
s = s.replace(anchor, yespage + anchor, 1)
p.write_text(s); print('factory yes-type OK')
