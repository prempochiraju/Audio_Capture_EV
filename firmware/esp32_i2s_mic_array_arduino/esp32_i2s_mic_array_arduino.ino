#include <Arduino.h>
#include "driver/i2s.h"

// Arduino ESP32 prototype for four INMP441 microphones using both I2S ports.
// Output is binary packetized 4-channel int32 PCM over Serial.

static constexpr uint32_t SAMPLE_RATE_HZ = 16000;
static constexpr size_t FRAMES_PER_PACKET = 128;
static constexpr uint32_t SERIAL_BAUD = 3000000;

static constexpr bool ALWAYS_ON_CAPTURE = true;
static constexpr int TRIGGER_PIN = 4;  // Active low when ALWAYS_ON_CAPTURE is false.

// X-axis pair on I2S0.
static constexpr int I2S0_BCLK = 26;
static constexpr int I2S0_WS = 25;
static constexpr int I2S0_DIN = 33;

// Y-axis pair on I2S1.
static constexpr int I2S1_BCLK = 14;
static constexpr int I2S1_WS = 27;
static constexpr int I2S1_DIN = 32;

struct __attribute__((packed)) PacketHeader {
  char magic[4];
  uint32_t seq;
  uint16_t frames;
  uint16_t reserved;
};

static int32_t xStereo[FRAMES_PER_PACKET * 2];
static int32_t yStereo[FRAMES_PER_PACKET * 2];
static int32_t fourChannel[FRAMES_PER_PACKET * 4];
static uint32_t packetSeq = 0;

bool captureEnabled() {
  if (ALWAYS_ON_CAPTURE) {
    return true;
  }
  return digitalRead(TRIGGER_PIN) == LOW;
}

void configureI2sPort(i2s_port_t port, int bclk, int ws, int din) {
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
  pins.bck_io_num = bclk;
  pins.ws_io_num = ws;
  pins.data_out_num = I2S_PIN_NO_CHANGE;
  pins.data_in_num = din;

  ESP_ERROR_CHECK(i2s_driver_install(port, &config, 0, nullptr));
  ESP_ERROR_CHECK(i2s_set_pin(port, &pins));
  ESP_ERROR_CHECK(i2s_zero_dma_buffer(port));
}

bool readStereoPacket(i2s_port_t port, int32_t *buffer, size_t frames) {
  size_t bytesRead = 0;
  const size_t targetBytes = frames * 2 * sizeof(int32_t);
  esp_err_t result = i2s_read(port, buffer, targetBytes, &bytesRead, portMAX_DELAY);
  return result == ESP_OK && bytesRead == targetBytes;
}

void interleaveFourChannels(size_t frames) {
  for (size_t i = 0; i < frames; ++i) {
    // INMP441 data is 24-bit left-justified in the 32-bit I2S word. Keep int32
    // samples for lossless transport; scale/normalize in the host decoder.
    fourChannel[(i * 4) + 0] = xStereo[(i * 2) + 0];  // x_negative
    fourChannel[(i * 4) + 1] = xStereo[(i * 2) + 1];  // x_positive
    fourChannel[(i * 4) + 2] = yStereo[(i * 2) + 0];  // y_negative
    fourChannel[(i * 4) + 3] = yStereo[(i * 2) + 1];  // y_positive
  }
}

void writePacket(size_t frames) {
  PacketHeader header = {{'M', '4', 'C', 'H'}, packetSeq++, static_cast<uint16_t>(frames), 0};
  Serial.write(reinterpret_cast<const uint8_t *>(&header), sizeof(header));
  Serial.write(reinterpret_cast<const uint8_t *>(fourChannel), frames * 4 * sizeof(int32_t));
}

void setup() {
  Serial.begin(SERIAL_BAUD);
  pinMode(TRIGGER_PIN, INPUT_PULLUP);

  configureI2sPort(I2S_NUM_0, I2S0_BCLK, I2S0_WS, I2S0_DIN);
  configureI2sPort(I2S_NUM_1, I2S1_BCLK, I2S1_WS, I2S1_DIN);
}

void loop() {
  if (!captureEnabled()) {
    delay(10);
    return;
  }

  bool okX = readStereoPacket(I2S_NUM_0, xStereo, FRAMES_PER_PACKET);
  bool okY = readStereoPacket(I2S_NUM_1, yStereo, FRAMES_PER_PACKET);
  if (!okX || !okY) {
    return;
  }

  interleaveFourChannels(FRAMES_PER_PACKET);
  writePacket(FRAMES_PER_PACKET);
}
