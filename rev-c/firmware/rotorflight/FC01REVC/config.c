#include "platform.h"
#include "io/serial.h"
#include "pg/motor.h"

void targetConfiguration(void)
{
    serialFindPortConfigurationMutable(SERIAL_PORT_USART7)->functionMask = FUNCTION_ESC_SENSOR;
    motorConfigMutable()->dev.useUnsyncedPwm = true;
}
