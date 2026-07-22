CXX ?= mpicxx
BUILD_DIR := build
TARGET := $(BUILD_DIR)/iot_mpi_simulator

CXXFLAGS := -O3 -std=c++17 -fopenmp -Wall -Wextra
LDLIBS := -lmosquitto

ifeq ($(OS),Windows_NT)
	TARGET := $(BUILD_DIR)/iot_mpi_simulator.exe
endif

.PHONY: all clean

all: $(TARGET)

$(TARGET): src/simulator.cpp
	mkdir -p $(BUILD_DIR)
	$(CXX) $(CXXFLAGS) $< -o $@ $(LDLIBS)

clean:
	rm -rf $(BUILD_DIR)

