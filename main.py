import json
import time

from src.simulator import Simulator


def main():
    simulator = Simulator("child01")

    print("=" * 60)
    print("       SMARTGUARDIAN - SIMULATION DES CAPTEURS")
    print("=" * 60)

    try:
        while True:
            data = simulator.measure()
            print("\nNouvelle mesure :")
            print(json.dumps(data, indent=4, ensure_ascii=False))
            time.sleep(2)

    except KeyboardInterrupt:
        print("\nSimulation arrêtée par l'utilisateur.")


if __name__ == "__main__":
    main()
