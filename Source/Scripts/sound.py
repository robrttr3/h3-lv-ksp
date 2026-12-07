"""Synthesize original, seamless mono engine loops and one-shot transients."""

import wave

import numpy as np

from assets import ROOT

RATE = 44100
COUNT = RATE * 8
SOUNDS = ROOT / "GameData" / "H3LaunchVehicle" / "Sounds"
FREQ = np.fft.rfftfreq(COUNT, 1/RATE)


def spectrum(rng, low, high, rolloff=.4):
    """Periodic filtered noise with a separately controlled bass floor."""
    phase = rng.uniform(-np.pi, np.pi, FREQ.size)
    energy = ((FREQ/low)**3 / (1 + (FREQ/low)**3)
              / (1 + (FREQ/high)**2.4) / (1 + FREQ/low)**rolloff)
    bins = energy * np.exp(1j*phase)
    bins[0] = bins[-1] = 0
    wave_data = np.fft.irfft(bins, COUNT)
    return wave_data / np.sqrt(np.mean(wave_data**2))


def engine_loop(key, seed):
    rng = np.random.default_rng(seed)
    t = np.arange(COUNT)/RATE
    if key == "le9":
        bass = spectrum(rng, 25, 115, .05)
        combustion = spectrum(rng, 75, 710, .25)
        jet = spectrum(rng, 460, 3740, .35)
        turbulence = spectrum(rng, 1.5, 28, .10)
        pump = np.sin(2*np.pi*186*t)+.21*np.sin(2*np.pi*372*t+.8)
        y = (.35*bass+.30*combustion+.135*jet)*(1+.11*np.tanh(turbulence)) + .019*pump
    elif key == "le5b3":
        bass = spectrum(rng, 29, 130, .16)
        exhaust = spectrum(rng, 84, 450, .42)
        air = spectrum(rng, 290, 1900, .64)
        jet = spectrum(rng, 920, 4200, .55)
        # Mix independent broadband layers without modulating the loop at
        # blade-like rates or adding a mechanical tonal component.
        y = .37*bass+.27*exhaust+.14*air+.047*jet
    else:
        bass = spectrum(rng, 19, 110, .05)
        combustion = spectrum(rng, 65, 570, .14)
        jet = spectrum(rng, 240, 2180, .36)
        turbulence = spectrum(rng, 3.5, 45, .11)
        shock = np.maximum(0, spectrum(rng, 51, 195, .10)-1.75)
        y = (.48*bass+.38*combustion+.15*jet)*(1+.24*np.tanh(turbulence)) + .15*shock
    return np.tanh(y*.66) / np.tanh(2.6)


def write(name, samples):
    pcm = np.int16(np.clip(samples, -.98, .98)*32767).astype("<i2")
    with wave.open(str(SOUNDS/(name+".wav")), "wb") as file:
        file.setnchannels(1)
        file.setsampwidth(2)
        file.setframerate(RATE)
        file.writeframes(pcm.tobytes())


def main():
    SOUNDS.mkdir(parents=True, exist_ok=True)
    for engine,seed,duration in (("le9",125,.97),("le5b3",337,.78),("srb3",347,.65)):
        loop = engine_loop(engine, seed)
        write(engine+"-running", loop)
        t = np.arange(int(RATE*duration))/RATE
        if engine == "srb3":
            envelope = np.minimum(t/.027,1)*np.exp(-t*5) * (1-(t/duration)**3)
            boom = np.sin(2*np.pi*(57*t+36*(1-np.exp(-19*t))/19))
            transient = .45*boom+.58*loop[:t.size]
        elif engine == "le5b3":
            attack = np.minimum(t/.19,1)**1.4
            envelope = attack * (1-(t/duration)**2) * np.exp(-t*1.35)
            surge = spectrum(np.random.default_rng(seed+1),35,288,.29)[:t.size]
            transient = .19*surge+.55*loop[:t.size]
        else:
            pulse = np.clip(t/(duration*.12), 0, 1)
            envelope = pulse * (1-(t/duration)**2) * np.exp(-t*1.9)
            spool = np.sin(2*np.pi*(70*t+120*t*t))
            transient = .21*spool+.66*loop[:t.size]
        write(engine+"-ignition", envelope*transient)
        t = np.arange(int(RATE*.68))/RATE
        release = (np.minimum(t/.052 if engine=="le5b3" else t/.018,1)
                   * np.exp(-t*(6.4 if engine=="le5b3" else 8))*(1-(t/.68)**3))
        write(engine+"-cutoff",.57*loop[-t.size:]*release)


if __name__ == "__main__":
    main()
