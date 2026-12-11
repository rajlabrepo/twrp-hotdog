# Inherit from common AOSP config
$(call inherit-product, $(SRC_TARGET_DIR)/product/base.mk)

# Enable project quotas and casefolding for emulated storage without sdcardfs
$(call inherit-product, $(SRC_TARGET_DIR)/product/emulated_storage.mk)

LOCAL_PATH := device/oneplus/hotdog

# define hardware platform
PRODUCT_PLATFORM := msmnile

# A/B support
AB_OTA_UPDATER := true

# A/B updater updatable partitions list. Keep in sync with the partition list
# with "_a" and "_b" variants in the device. Note that the vendor can add more
# more partitions to this list for the bootloader and radio.
AB_OTA_PARTITIONS += \
	boot \
	system \
	system_ext \
	vendor \
	vbmeta \
	dtbo

PRODUCT_PACKAGES += \
    otapreopt_script \
    update_engine \
    update_engine_sideload \
    update_verifier

AB_OTA_POSTINSTALL_CONFIG += \
    RUN_POSTINSTALL_system=true \
    POSTINSTALL_PATH_system=system/bin/otapreopt_script \
    FILESYSTEM_TYPE_system=ext4 \
    POSTINSTALL_OPTIONAL_system=true

# Dynamic partitions
PRODUCT_USE_DYNAMIC_PARTITIONS := true

# FastbootD
PRODUCT_PACKAGES += \
    android.hardware.fastboot@1.1-impl-mock \
    fastbootd \
    resetprop

# qcom decryption
PRODUCT_PACKAGES += \
    qcom_decrypt \
    qcom_decrypt_fbe

# Soong namespaces
PRODUCT_SOONG_NAMESPACES += \
    $(LOCAL_PATH)

# tzdata
PRODUCT_PACKAGES_ENG += \
    tzdata_twrp

PRODUCT_BUILD_RECOVERY_IMAGE := true

# Crypto (FBE v2, ported from AXP/sfX tree device.mk 2026-12-11;
# forces FBE v2 regardless of shipping API level)
PRODUCT_PROPERTY_OVERRIDES += \
        ro.crypto.volume.metadata.method=dm-default-key \
        ro.crypto.dm_default_key.options_format.version=2

# Adoptable storage / volume encryption modes (AXP tree; wrappedkey_v0
# intentionally NOT applied - phone crDroid fstab does not use it, test-note)
PRODUCT_PROPERTY_OVERRIDES += \
        ro.crypto.volume.contents_mode=aes-256-xts \
        ro.crypto.volume.filenames_mode=aes-256-cts \
        ro.crypto.volume.options=aes-256-xts:aes-256-cts:v2+inlinecrypt_optimized
