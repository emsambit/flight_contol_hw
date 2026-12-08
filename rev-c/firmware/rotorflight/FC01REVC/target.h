#pragma once

#define TARGET_BOARD_IDENTIFIER "FC1C"
#define USBD_PRODUCT_STRING "FC01 Rev C"
#define USE_TARGET_CONFIG

#define LED0_PIN PA0
#define LED0_INVERTED // Active high through R12 and D4.
#define USE_BEEPER
#define BEEPER_PIN PB0
#define BEEPER_INVERTED
#define BEEPER_PWM_HZ 2500

#define USE_SPI
#define USE_SPI_DEVICE_1
#define SPI1_SCK_PIN PA5
#define SPI1_MISO_PIN PA6
#define SPI1_MOSI_PIN PA7
#define USE_FLASH
#define USE_FLASHFS
#define USE_FLASH_M25P16
#define FLASH_SPI_INSTANCE SPI1
#define FLASH_CS_PIN PA4

#define USE_SPI_DEVICE_2
#define SPI2_SCK_PIN PB13
#define SPI2_MISO_PIN PB14
#define SPI2_MOSI_PIN PB15
#define USE_GYRO
#define USE_ACC
#define USE_GYRO_SPI_ICM42688P
#define USE_ACC_SPI_ICM42688P
#define USE_GYRO_EXTI
#define GYRO_1_SPI_INSTANCE SPI2
#define GYRO_1_CS_PIN PB12
#define GYRO_1_EXTI_PIN PC4 // FIX-011: U7.4 INT1 (IMU_INT, U1.32) drives gyro sync.
#define GYRO_1_ALIGN CW0_DEG_FLIP // VERIFY yaw and axis signs on the bottom-side U7.

#define USE_SPI_DEVICE_4
#define SPI4_SCK_PIN PE2
#define SPI4_MISO_PIN PE5
#define SPI4_MOSI_PIN PE6
#define USE_RX_SPI
#define USE_RX_CC2500
#define USE_RX_FRSKY_SPI_D
#define USE_RX_FRSKY_SPI_X
#define USE_RX_FRSKY_SPI_TELEMETRY
#define RX_SPI_INSTANCE SPI4
#define RX_NSS_PIN PE4
#define RX_SPI_EXTI_PIN PE3
#define RX_SPI_DEFAULT_PROTOCOL RX_SPI_FRSKY_X
// FIX-011 RF_GDO2 PE15 (U11.3): not assigned. The Rotorflight 4.6.0 CC2500 drivers use only GDO0
// (RX_SPI_EXTI_PIN) and never program IOCFG2, so no resource exists for GDO2. Leave PE15 an input.

#define USE_I2C
#define USE_I2C_DEVICE_1
#define I2C1_SCL PB6
#define I2C1_SDA PB7
#define I2C1_CLOCKSPEED 400
#define USE_I2C_DEVICE_2
#define I2C2_SCL PB10
#define I2C2_SDA PB11
#define I2C2_CLOCKSPEED 400
#define USE_BARO
#define USE_BARO_BMP388 // D-14: a BMP390 (chip ID 0x60) needs patches/0001-bmp388-accept-bmp390-chip-id.patch on 4.6.0.
#define BARO_I2C_INSTANCE I2CDEV_1
// FIX-011 BARO_INT PE12 (U9.7): not assigned as BARO_EOC_PIN. The 4.6.0 BMP388 EXTI handler only reads
// INT_STATUS with a blocking I2C read in interrupt context; the baro task still polls. No benefit, extra I2C1 traffic.
// FIX-011 MAG_INT PE10 (U8.15): not assigned as MAG_INT_EXTI. 4.6.0 has no MMC5983MA driver; only the HMC5883L
// driver reads MAG_INT_EXTI, and an external HMC5883L would not be wired to PE10.

#define USE_VCP
#define USE_USB_DETECT
#define USB_DETECT_PIN PA9 // FIX-028: VBUS via R15 3.3k / R16 5.6k (x0.629; 5.0 V -> 3.15 V). PA9 is FT_u.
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
#define UART7_RX_PIN PE7
#define USE_UART8
#define UART8_TX_PIN PE1
#define UART8_RX_PIN PE0
#define SERIAL_PORT_COUNT 6
#define SERIALRX_PROVIDER SERIALRX_CRSF
#define SERIALRX_UART SERIAL_PORT_USART6
#define DEFAULT_RX_FEATURE FEATURE_RX_SERIAL
#define USE_ESC_SENSOR
#define USE_FREQ_SENSOR
#define DEFAULT_FEATURES (FEATURE_ESC_SENSOR | FEATURE_FREQ_SENSOR)

#define USE_SDCARD
#define USE_SDCARD_SDIO
#define SDIO_DEVICE SDIODEV_1
#define SDIO_USE_4BIT true
#define SDIO_CK_PIN PC12
#define SDIO_CMD_PIN PD2
#define SDIO_D0_PIN PC8
#define SDIO_D1_PIN PC9
#define SDIO_D2_PIN PC10
#define SDIO_D3_PIN PC11
#define SDCARD_DETECT_PIN PD3
#define SDCARD_DETECT_INVERTED
#define USE_BLACKBOX
#define ENABLE_BLACKBOX_LOGGING_ON_SDCARD_BY_DEFAULT

#define USE_DMA
#define USE_ADC
#define ADC_INSTANCE ADC1
#define ADC1_DMA_OPT 8
#define VBAT_ADC_PIN PC0
#define CURRENT_METER_ADC_PIN PC1
#define DEFAULT_VOLTAGE_METER_SOURCE VOLTAGE_METER_ADC
#define VOLTAGE_SCALE_DEFAULT 512   // 41.2k/10k divider: 512/100 = 5.12
#define VOLTAGE_DIVIDER_DEFAULT 100
#define DEFAULT_CURRENT_METER_SOURCE CURRENT_METER_ADC
#define CURRENT_METER_SCALE_DEFAULT 2062 // Example ESC, 400 mV/A before the board divider.

#define ENABLE_DSHOT_DMAR DSHOT_DMAR_OFF
#define DSHOT_BITBANG_DEFAULT DSHOT_BITBANG_OFF

#define TARGET_IO_PORTA (0xffff & ~(BIT(13) | BIT(14)))
#define TARGET_IO_PORTB 0xffff
#define TARGET_IO_PORTC 0xffff
#define TARGET_IO_PORTD 0xffff
#define TARGET_IO_PORTE 0xffff

#define USABLE_TIMER_CHANNEL_COUNT 10
#define USED_TIMERS (TIM_N(1) | TIM_N(2) | TIM_N(3) | TIM_N(4) | TIM_N(5))
