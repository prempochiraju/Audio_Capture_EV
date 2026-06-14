#include <Arduino.h>
#include "driver/i2s.h"

static constexpr uint32_t SAMPLE_RATE_HZ = 16000;
static constexpr size_t FRAMES_PER_PACKET = 128;
static constexpr uint32_t SERIAL_BAUD = 921600;
static constexpr bool PRINT_READABLE_LEVELS = false;
static constexpr uint32_t READABLE_PRINT_INTERVAL_MS = 300;

static constexpr int I2S_BCLK = 4;
static constexpr int I2S_WS = 5;
static constexpr int I2S_DIN = 6;

struct __attribute__((packed)) PacketHeader {
  char magic[4];
  uint32_t seq;
  uint16_t frames;
  uint16_t reserved;
};

static int32_t stereo[FRAMES_PER_PACKET * 2];
static uint32_t packetSeq = 0;

void configureI2s() {
  i2s_config_t config = {};
  config.mode = static_cast<i2s_mode_t>(I2S_MODE_MASTER | I2S_MODE_RX);
  config.sample_rate = SAMPLE_RATE_HZ;
  config.bits_per_sample = I2S_BITS_PER_SAMPLE_32BIT;
  config.channel_format = I2S_CHANNEL_FMT_RIGHT_LEFT;
  config.communication_format = I2S_COMM_FORMAT_STAND_I2S;
  config.intr_alloc_flags = ESP_INTR_FLAG_LEVEL1;
  config.dma_buf_count = 8;
  config.dma_buf_len = FRAMES_PER_PACKET;
  config.use_apll = true;
  config.tx_desc_auto_clear = false;
  config.fixed_mclk = 0;

  i2s_pin_config_t pins = {};
  pins.bck_io_num = I2S_BCLK;
  pins.ws_io_num = I2S_WS;
  pins.data_out_num = I2S_PIN_NO_CHANGE;
  pins.data_in_num = I2S_DIN;

  ESP_ERROR_CHECK(i2s_driver_install(I2S_NUM_0, &config, 0, nullptr));
  ESP_ERROR_CHECK(i2s_set_pin(I2S_NUM_0, &pins));
  ESP_ERROR_CHECK(i2s_zero_dma_buffer(I2S_NUM_0));
}

void setup() {
  Serial.begin(SERIAL_BAUD);
  delay(1500);
  configureI2s();
}

void loop() {
  size_t bytesRead = 0;
  const size_t targetBytes = FRAMES_PER_PACKET * 2 * sizeof(int32_t);
  esp_err_t result = i2s_read(I2S_NUM_0, stereo, targetBytes, &bytesRead, pdMS_TO_TICKS(1000));
  if (result != ESP_OK || bytesRead != targetBytes) {
    Serial.print("I2S read failed: result=");
    Serial.print(result);
    Serial.print(" bytes=");
    Serial.println(bytesRead);
    delay(1000);
    return;
  }

  if (PRINT_READABLE_LEVELS) {
    int64_t leftSum = 0;
    int64_t rightSum = 0;
    for (size_t i = 0; i < FRAMES_PER_PACKET; ++i) {
      leftSum += abs(stereo[(i * 2) + 0] >> 14);
      rightSum += abs(stereo[(i * 2) + 1] >> 14);
    }

    Serial.print("L=");
    Serial.print(leftSum / FRAMES_PER_PACKET);
    Serial.print(" R=");
    Serial.println(rightSum / FRAMES_PER_PACKET);
    delay(READABLE_PRINT_INTERVAL_MS);
    return;
  }

  PacketHeader header = {{'M', '2', 'C', 'H'}, packetSeq++, FRAMES_PER_PACKET, 0};
  Serial.write(reinterpret_cast<const uint8_t *>(&header), sizeof(header));
  Serial.write(reinterpret_cast<const uint8_t *>(stereo), targetBytes);
}
