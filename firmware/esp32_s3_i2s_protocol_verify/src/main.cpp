#include <Arduino.h>
#include "driver/i2s.h"

static constexpr uint32_t SAMPLE_RATE_HZ = 16000;
static constexpr size_t FRAMES_PER_PACKET = 64;
static constexpr uint32_t SERIAL_BAUD = 3000000;
static constexpr size_t STEREO_SAMPLES_PER_PACKET = FRAMES_PER_PACKET * 2;
static constexpr size_t STEREO_BYTES_PER_PACKET = STEREO_SAMPLES_PER_PACKET * sizeof(int32_t);

static constexpr int BUS0_BCLK = 4;
static constexpr int BUS0_WS = 5;
static constexpr int BUS0_DIN = 6;

static constexpr int BUS1_BCLK = 15;
static constexpr int BUS1_WS = 16;
static constexpr int BUS1_DIN = 17;

struct __attribute__((packed)) PacketHeader {
  char magic[4];
  uint32_t seq;
  uint16_t frames;
  uint8_t busCount;
  uint8_t status;
  uint16_t bus0Bytes;
  uint16_t bus1Bytes;
};

static int32_t bus0[STEREO_SAMPLES_PER_PACKET];
static int32_t bus1[STEREO_SAMPLES_PER_PACKET];
static uint32_t packetSeq = 0;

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

uint8_t readStereoBus(i2s_port_t port, int32_t *buffer, uint16_t *bytesReadOut) {
  size_t bytesRead = 0;
  esp_err_t result = i2s_read(port, buffer, STEREO_BYTES_PER_PACKET, &bytesRead, pdMS_TO_TICKS(50));
  *bytesReadOut = static_cast<uint16_t>(bytesRead);
  if (result != ESP_OK || bytesRead != STEREO_BYTES_PER_PACKET) {
    memset(buffer, 0, STEREO_BYTES_PER_PACKET);
    return 1;
  }
  return 0;
}

void setup() {
  Serial.begin(SERIAL_BAUD);
  delay(500);
  configureI2sPort(I2S_NUM_0, BUS0_BCLK, BUS0_WS, BUS0_DIN);
  configureI2sPort(I2S_NUM_1, BUS1_BCLK, BUS1_WS, BUS1_DIN);
}

void loop() {
  uint16_t bus0Bytes = 0;
  uint16_t bus1Bytes = 0;
  uint8_t status = 0;

  status |= readStereoBus(I2S_NUM_0, bus0, &bus0Bytes) << 0;
  status |= readStereoBus(I2S_NUM_1, bus1, &bus1Bytes) << 1;

  PacketHeader header = {
      {'P', 'V', '4', 'C'},
      packetSeq++,
      static_cast<uint16_t>(FRAMES_PER_PACKET),
      2,
      status,
      bus0Bytes,
      bus1Bytes,
  };

  Serial.write(reinterpret_cast<const uint8_t *>(&header), sizeof(header));
  Serial.write(reinterpret_cast<const uint8_t *>(bus0), STEREO_BYTES_PER_PACKET);
  Serial.write(reinterpret_cast<const uint8_t *>(bus1), STEREO_BYTES_PER_PACKET);
}

