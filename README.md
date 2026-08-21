# Zenith_

Komputer pokładowy dla rakiety do rejestracji parametrów lotu rakiety z wykorzystaniem Raspberry Pi Zero.

## Opis projektu

Program odczytuje dane z czujników:
- IMU Adafruit LSM6DSO32/LSM6DSOX
- barometr BMP390

Następnie dane są filtrowane i przetwarzane w czasie rzeczywistym.

Program wyznacza m.in.:
- ciśnienie,
- wysokość,
- prędkość pionową,
- przechylenie (roll),
- pochylenie (pitch),
- stan lotu,
- moment wystąpienia apogeum.

## Wykorzystane biblioteki

Przed uruchomieniem programu należy zainstalować wymagane biblioteki zgodnie z instrukcjami producentów:

- `Adafruit Blinka`
- `adafruit-circuitpython-lsm6ds` (https://learn.adafruit.com/lsm6dsox-and-ism330dhc-6-dof-imu?view=all)
- `adafruit-circuitpython-bmp3xx` (https://learn.adafruit.com/adafruit-bmp388-bmp390-bmp3xx/python-circuitpython) 

Instalacja może być wykonana za pomocą `pip`.

## Jak działa program?

### 1. Odczyt danych

Program odczytuje:
- ciśnienie i temperaturę z BMP390,
- przyspieszenie i prędkość kątową z IMU.

### 2. Filtracja ciśnienia

Ciśnienie jest filtrowane za pomocą filtru dolnoprzepustowego, aby ograniczyć wpływ szumu pomiarowego.

### 3. Filtr komplementarny

Dane z akcelerometru i żyroskopu są łączone (fuzja sensoryczna) za pomocą filtru komplementarnego.

Na tej podstawie wyznaczane są:
- roll,
- pitch.

### 4. Wyznaczanie wysokości

Wysokość jest obliczana na podstawie zmiany ciśnienia względem ciśnienia początkowego.

### 5. Wyznaczanie prędkości pionowej

Prędkość pionowa jest wyznaczana na podstawie zmiany wysokości w czasie:

`v = dh / dt`

### 6. Detekcja apogeum

Program wykrywa rozpoczęcie lotu na podstawie:
- spadku ciśnienia,
- dodatniej prędkości pionowej.

Apogeum jest wykrywane, gdy prędkość pionowa zmienia znak z dodatniego na ujemny.

## Rejestracja danych

Podczas działania programu dane są zapisywane do pliku tekstowego.

Nazwa pliku jest tworzona automatycznie na podstawie daty i godziny rozpoczęcia pomiaru, np.:

`flight_2026-08-21_14-30-15.txt`

Dzięki temu kolejne pomiary nie nadpisują poprzednich.

## Uruchomienie

Po zainstalowaniu wymaganych bibliotek należy uruchomić:

```bash
python main.py
