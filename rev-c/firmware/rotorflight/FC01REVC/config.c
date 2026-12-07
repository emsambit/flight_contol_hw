#include "platform.h"
#include "io/serial.h"
#include "pg/motor.h"
#include "pg/mixer.h"

void targetConfiguration(void)
{
    serialFindPortConfigurationMutable(SERIAL_PORT_USART7)->functionMask = FUNCTION_ESC_SENSOR;
    motorConfigMutable()->dev.useUnsyncedPwm = true;
    // J14 (PA15) is MOTOR 2: motorized tail by default. For a servo tail: resource MOTOR 2 NONE, resource SERVO 4 A15, tail mode Variable.
    mixerConfigMutable()->tail_rotor_mode = TAIL_MODE_MOTORIZED;
}
