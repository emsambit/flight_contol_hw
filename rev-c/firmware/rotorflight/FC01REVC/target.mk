H743xI_TARGETS += $(TARGET)
HSE_VALUE = 8000000
FEATURES += VCP ONBOARDFLASH SDCARD_SDIO

TARGET_SRC += \
    drivers/accgyro/accgyro_mpu.c \
    drivers/accgyro/accgyro_spi_icm426xx.c \
    drivers/barometer/barometer_bmp388.c \
    drivers/rx/rx_cc2500.c \
    rx/cc2500_common.c \
    rx/cc2500_frsky_d.c \
    rx/cc2500_frsky_shared.c \
    rx/cc2500_frsky_x.c
