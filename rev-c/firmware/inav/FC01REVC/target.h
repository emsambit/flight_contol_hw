#pragma once

#define TARGET_BOARD_IDENTIFIER "FC1C"
#define USBD_PRODUCT_STRING "FC01 Rev C"

#define USE_TARGET_CONFIG

#define LED0 PA0
#define LED0_INVERTED // Active high through R12 and D4.
#define BEEPER PB0
#define BEEPER_INVERTED
#define BEEPER_PWM_FREQUENCY 2500

#define USE_SPI
#define USE_SPI_DEVICE_1
#define SPI1_SCK_PIN PA5
#define SPI1_MISO_PIN PA6
#define SPI1_MOSI_PIN PA7
#define USE_FLASHFS
#define USE_FLASH_M25P16
#define M25P16_SPI_BUS BUS_SPI1
#define M25P16_CS_PIN PA4

#define USE_SPI_DEVICE_2
#define SPI2_SCK_PIN PB13
#define SPI2_MISO_PIN PB14
#define SPI2_MOSI_PIN PB15
#define USE_TARGET_IMU_HARDWARE_DESCRIPTORS
#define USE_IMU_ICM42605 // This backend also probes the ICM-42688-P.
#define ICM42605_SPI_BUS BUS_SPI2
#define ICM42605_CS_PIN PB12
// FIX-011: U7.4 INT1 (IMU_INT) on PC4, recorded as the bus-device IRQ pin. INAV 8.0.1 bus.c stores it but no
// driver initialises or reads it (no gyro EXTI sync in INAV 8); the pin stays an input.
#define ICM42605_EXTI_PIN PC4
#define IMU_ICM42605_ALIGN CW0_DEG_FLIP // VERIFY yaw and axis signs on the bottom-side U7.

// INAV 8 has no MMC5983MA backend. Supported external compasses go on J8.
#define USE_I2C
#define USE_I2C_DEVICE_1
#define I2C1_SCL PB6
#define I2C1_SDA PB7
#define USE_I2C_DEVICE_2
#define I2C2_SCL PB10
#define I2C2_SDA PB11
#define USE_BARO
#define USE_BARO_BMP388 // 8.0.1 driver accepts chip ID 0x50 (BMP388) and 0x60 (BMP390, D-14).
#define BARO_I2C_BUS BUS_I2C1
// FIX-011 BARO_INT PE12 / MAG_INT PE10: not assigned. INAV 8.0.1 baro and compass drivers poll; no driver
// reads busDev->irqPin, and there is no MMC5983MA backend.
#define USE_MAG
#define USE_MAG_ALL
#define MAG_I2C_BUS BUS_I2C2

// INAV 8 has no CC2500 SPI RX. Use the serial receiver at J7. FIX-011: RF_GDO2 PE15 unused.
#define USE_VCP
// FIX-028: USB_VBUS_SENSE (PA9, R15 3.3k / R16 5.6k) is deliberately not USB_DETECT_PIN. INAV 8.0.1
// drivers/usb_io.c usbCableDetectInit() configures that pin IOCFG_OUT_PP (an output). VCP works without it.
#define USE_UART2
#define UART2_TX_PIN PA2
#define UART2_RX_PIN PA3
#define USE_UART4
#define UART4_TX_PIN PD1
#define UART4_RX_PIN PD0
#define USE_UART6
#define UART6_TX_PIN PC6
#define UART6_RX_PIN PC7
#define USE_UART7
#define UART7_RX_PIN PE7 // ESC telemetry (J2.4).
#define USE_UART8
#define UART8_TX_PIN PE1
#define UART8_RX_PIN PE0
#define SERIAL_PORT_COUNT 6
#define DEFAULT_RX_TYPE RX_TYPE_SERIAL
#define SERIALRX_PROVIDER SERIALRX_CRSF
#define SERIALRX_UART SERIAL_PORT_USART6

#define USE_SDCARD
#define USE_SDCARD_SDIO
#define SDCARD_SDIO_DEVICE SDIODEV_1 // H7 driver supplies PC8-12 and PD2.
#define SDCARD_SDIO_4BIT
#define SDCARD_DETECT_PIN PD3
#define SDCARD_DETECT_INVERTED
#define ENABLE_BLACKBOX_LOGGING_ON_SDCARD_BY_DEFAULT

#define USE_ADC
#define ADC_INSTANCE ADC1
#define ADC_CHANNEL_1_PIN PC0
#define ADC_CHANNEL_2_PIN PC1
#define VBAT_ADC_CHANNEL ADC_CHN_1
#define CURRENT_METER_ADC_CHANNEL ADC_CHN_2
#define VBAT_SCALE_DEFAULT 512   // 41.2k/10k divider = 5.12
#define CURRENT_METER_SCALE 2062 // Example ESC, 400 mV/A before the board divider.

#define DEFAULT_FEATURES (FEATURE_VBAT | FEATURE_CURRENT_METER | FEATURE_BLACKBOX)
#define TARGET_IO_PORTA (0xffff & ~(BIT(13) | BIT(14)))
#define TARGET_IO_PORTB 0xffff
#define TARGET_IO_PORTC 0xffff
#define TARGET_IO_PORTD 0xffff
#define TARGET_IO_PORTE 0xffff
#define MAX_PWM_OUTPUT_PORTS 8
#define USE_DSHOT
#define USE_ESC_SENSOR
