#include <stdint.h>

#include "platform.h"
#include "drivers/io.h"
#include "drivers/dma.h"
#include "drivers/timer.h"
#include "drivers/timer_def.h"

// Rotorflight H7 DEF_TIM arguments end in flags, channel DMA option, update DMA option.
const timerHardware_t timerHardware[USABLE_TIMER_CHANNEL_COUNT] = {
    DEF_TIM(TIM1, CH1, PE9,  TIM_USE_MOTOR,  0, 0, 11), // M1, main ESC (J2.5)
    DEF_TIM(TIM1, CH2, PE11, TIM_USE_NONE,   0, 1, 11), // M2, spare in main ESC bank
    DEF_TIM(TIM1, CH3, PE13, TIM_USE_NONE,   0, 2, 11), // M3, spare in main ESC bank
    DEF_TIM(TIM1, CH4, PE14, TIM_USE_NONE,   0, 3, 11), // M4, spare in main ESC bank
    DEF_TIM(TIM4, CH1, PD12, TIM_USE_SERVO,  0, 4, 12), // M5, swash S1 (J11.1)
    DEF_TIM(TIM4, CH2, PD13, TIM_USE_SERVO,  0, 5, 12), // M6, swash S2 (J12.1)
    DEF_TIM(TIM4, CH3, PD14, TIM_USE_SERVO,  0, 6, 12), // M7, swash S3 (J13.1)
    DEF_TIM(TIM2, CH1, PA15, TIM_USE_MOTOR,  0, 7, 13), // M8, tail motor ESC = MOTOR 2 (J14.1); own TIM2 timebase
    DEF_TIM(TIM5, CH2, PA1,  TIM_USE_FREQ,   0, 9, 14), // FREQ 1, AF2, edge IRQ
    DEF_TIM(TIM3, CH3, PB0,  TIM_USE_BEEPER, 0, 10, 15), // Passive beeper PWM, AF2
};
