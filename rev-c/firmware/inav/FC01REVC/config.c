#include "platform.h"

#include "fc/config.h"
#include "io/serial.h"

void targetConfiguration(void)
{
    const int escPort = findSerialPortIndexByIdentifier(SERIAL_PORT_USART7);
    serialConfigMutable()->portConfigs[escPort].functionMask = FUNCTION_ESCSERIAL;
    beeperConfigMutable()->pwmMode = true;
}
