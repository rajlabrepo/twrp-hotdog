#!/bin/bash
# Make dual-slot flashable zip from recovery.img (same build output).
# Usage: make-flashable-zip.sh <recovery.img> <output.zip>
set -euo pipefail
IMG="$1"; OUT="$2"
SIZE=$(stat -c %s "$IMG")
WORK=$(mktemp -d)
mkdir -p "$WORK/META-INF/com/google/android"
cp "$IMG" "$WORK/recovery.img"
cat > "$WORK/META-INF/com/google/android/updater-script" <<'EOF'
# TWRP hotdog by Billumia
EOF
cat > "$WORK/META-INF/com/google/android/update-binary" <<EOF
#!/sbin/sh
# TWRP for OnePlus 7T Pro (hotdog) by Billumia
# Flashes recovery to BOTH slots (recovery_a and recovery_b)
OUTFD=\$2
ZIPFILE=\$3
ui_print() { echo "ui_print \$1" > /proc/self/fd/\$OUTFD; echo "ui_print" > /proc/self/fd/\$OUTFD; }
abort() { ui_print "ERROR: \$1"; exit 1; }
ui_print "=================================================="
ui_print "TWRPBILLUM   IA      HO   TDOGTWRP     BILLUMIA"
ui_print "HOTDOGTWRP   BI      LL   UM     IA    HO     TD"
ui_print "    OG       TW  RP  BI   LL     UM    IA     HO"
ui_print "    TD       OG  TW  RP   BILLUMIA     HOTDOGTW"
ui_print "    RP       BI  LL  UM   IA  HO       TD"
ui_print "    OG        TW RP BI    LL   UM      IA"
ui_print "    HO         TD  OG     TW    RP     BI"
ui_print "        Recovery for OnePlus 7T Pro (hotdog)"
ui_print "        by Billumia"
ui_print "        Installing to both slots..."
ui_print "=================================================="
DEVICE=\$(getprop ro.product.device)
case "\$DEVICE" in
  hotdog|OnePlus7TPro) ;;
  *) abort "Wrong device: \$DEVICE (expected hotdog)" ;;
esac
mkdir -p /tmp/twrp-install || abort "Cannot create work directory"
cd /tmp/twrp-install || abort "Cannot enter work directory"
unzip -o "\$ZIPFILE" recovery.img >/dev/null 2>&1 || abort "Cannot extract recovery.img"
[ -f recovery.img ] || abort "recovery.img missing in zip"
IMG_SIZE=\$(stat -c %s recovery.img)
[ "\$IMG_SIZE" = "$SIZE" ] || abort "Image size mismatch: \$IMG_SIZE"
ui_print "Image size OK: \$IMG_SIZE bytes"
for SLOT in a b; do
  PART=/dev/block/bootdevice/by-name/recovery_\$SLOT
  [ -b "\$PART" ] || abort "Partition not found: \$PART"
  ui_print "Flashing recovery_\$SLOT ..."
  dd if=recovery.img of="\$PART" bs=1048576 || abort "Flash failed: recovery_\$SLOT"
  sync
  ui_print "recovery_\$SLOT done"
done
rm -rf /tmp/twrp-install
ui_print "Done. TWRP installed to both slots."
exit 0
EOF
chmod +x "$WORK/META-INF/com/google/android/update-binary"
(cd "$WORK" && zip -r -q "$OUT" META-INF recovery.img)
rm -rf "$WORK"
echo "Made $OUT (image $SIZE bytes)"
unzip -l "$OUT"
