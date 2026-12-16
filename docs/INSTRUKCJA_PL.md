# Instrukcja krok po kroku – Windows + VS Code + symulator FOSSBot

Cel: na Windowsie uruchomić symulator FOSSBot (Gazebo + RViz) oraz nasz węzeł `click_control`
(klik nad środkiem okna → robot jedzie do przodu, klik pod środkiem → do tyłu).

Jak to działa: ROS 2 Jazzy działa w kontenerze Docker (obraz `ros2_fossbot_edu` – ten sam co
na laboratoriach), Docker działa w WSL2 (Ubuntu 24.04), a okna Gazebo/RViz/OpenCV są
wyświetlane na pulpicie Windowsa przez WSLg. VS Code łączy się z kontenerem przez rozszerzenie
**Dev Containers**, więc terminale w VS Code działają już „w środku” ROS-a.

```
Windows ── VS Code ──(WSL)──> Ubuntu 24.04 ──(Docker)──> kontener ros2_fossbot_edu
                                                         ├─ Gazebo + RViz (symulator)
                                                         └─ click_control (nasz węzeł)
```

Potrzebne: Windows 10 22H2 lub Windows 11, ok. 25 GB wolnego miejsca, ok. 45 min
(z czego 15–25 min to budowanie obrazu).

---

## Krok 1. WSL2 + Ubuntu 24.04

1. Otwórz **PowerShell jako administrator** i wpisz:
   ```powershell
   wsl --install -d Ubuntu-24.04
   ```
2. Uruchom ponownie komputer, jeśli instalator o to poprosi.
3. Otwórz **Ubuntu 24.04** z menu Start, ustaw nazwę użytkownika i hasło (hasło przyda się do `sudo`).
4. W PowerShell zaktualizuj WSL (WSLg = okna Linuxa na Windowsie) i sprawdź wersję:
   ```powershell
   wsl --update
   wsl -l -v
   ```
   Przy `Ubuntu-24.04` w kolumnie VERSION musi być **2**.
5. W terminalu Ubuntu sprawdź, czy działa WSLg:
   ```bash
   ls /mnt/wslg/.X11-unix/        # powinno pokazać: X0
   ```

> Jeżeli masz już WSL z Ubuntu 24.04 – pomiń instalację, zrób tylko `wsl --update`.

## Krok 2. Docker Engine w Ubuntu (WSL)

Docker Desktop nie jest potrzebny – Docker instalujemy bezpośrednio w Ubuntu.
W terminalu **Ubuntu**:

```bash
sudo apt update && sudo apt install -y curl git
curl -fsSL https://get.docker.com | sudo sh
sudo usermod -aG docker $USER
```

Skrypt Dockera wypisze ostrzeżenie „WSL DETECTED…” i odczeka 20 s – to normalne, nie przerywaj go.

Następnie w **PowerShell**: `wsl --shutdown`, i otwórz Ubuntu ponownie. Sprawdź:

```bash
docker run --rm hello-world
```

Powinien pojawić się komunikat „Hello from Docker!”.
Jeżeli widzisz `Cannot connect to the Docker daemon`, uruchom `sudo service docker start`.

## Krok 3. Obraz symulatora `ros2_fossbot_edu`

W terminalu **Ubuntu** (repozytorium symulatora trzymamy w katalogu domowym WSL, nie na dysku C:
– tak jest szybciej):

```bash
cd ~
git clone https://github.com/LRMPUT/FOSSBotEduSim.git
cd FOSSBotEduSim
bash build_image.sh
```

Budowanie trwa 15–25 min i pobiera kilka GB. Sprawdzenie:

```bash
docker images | grep ros2_fossbot_edu
```

## Krok 4. Rozszerzenia VS Code

W VS Code (na Windowsie) otwórz panel rozszerzeń (`Ctrl+Shift+X`) i zainstaluj:

| Rozszerzenie | ID | Po co |
|---|---|---|
| WSL | `ms-vscode-remote.remote-wsl` | otwieranie folderów przez Ubuntu |
| Dev Containers | `ms-vscode-remote.remote-containers` | praca wewnątrz kontenera ROS 2 |
| Python | `ms-python.python` | podpowiedzi / lintowanie Pythona (zainstaluje się też w kontenerze) |

Albo z PowerShell:

```powershell
code --install-extension ms-vscode-remote.remote-wsl
code --install-extension ms-vscode-remote.remote-containers
code --install-extension ms-python.python
```

Po otwarciu folderu projektu VS Code sam zaproponuje te rozszerzenia (plik `.vscode/extensions.json`).

## Krok 5. Otwarcie projektu w kontenerze

0. **Jednorazowo:** jeżeli w projekcie jest folder `vscode-config`, przenieś jego zawartość
   do `.devcontainer` i `.vscode` (polecenia w `vscode-config/README_PRZENIES.md`):
   ```powershell
   cd "C:\Users\hades\Desktop\Studies\term 7\Robots\Project"
   Move-Item vscode-config\devcontainer .devcontainer
   Move-Item vscode-config\vscode .vscode
   Remove-Item -Recurse vscode-config
   ```
1. Otwórz folder projektu **przez WSL**. Najprościej z terminala Ubuntu:
   ```bash
   cd "/mnt/c/Users/hades/Desktop/Studies/term 7/Robots/Project"
   code .
   ```
   (albo w VS Code: `F1` → **WSL: Connect to WSL** → *File → Open Folder* → ta sama ścieżka).
   W lewym dolnym rogu VS Code musi być zielony napis **WSL: Ubuntu-24.04**.
2. `F1` → **Dev Containers: Reopen in Container**.
   Za pierwszym razem trwa to 1–3 min: VS Code instaluje się w kontenerze i uruchamia
   `scripts/post_create.sh`, który buduje pakiet (`colcon build`).
   W lewym dolnym rogu pojawi się **Dev Container: FOSSBot ROS 2 Jazzy**.
3. Otwórz terminal (*Terminal → New Terminal*, skrót ``Ctrl+` ``). Prompt wygląda jak
   `fossbot@...:/workspaces/Project$` – jesteś w kontenerze z ROS 2.

> Pliki edytujesz normalnie w VS Code – to te same pliki, które są w folderze na Windowsie.

## Krok 6. Podgląd robota (symulator)

W terminalu VS Code (w kontenerze):

```bash
ros2 launch fossbot_educational_description single.launch.py world:=simple_shapes.sdf
```

Na pulpicie Windowsa otworzą się okna **Gazebo** (świat z robotem i bryłami) i **RViz**.
Pierwsze uruchomienie może trwać ok. minuty. Rendering idzie na CPU (WSLg), więc Gazebo może
działać wolniej – to normalne. Jeśli komputer nie nadąża, dodaj `rviz:=false`.

Szybki test, czy robot reaguje (drugi terminal – ikona `+` w panelu terminala):

```bash
ros2 topic pub --once /cmd_vel geometry_msgs/msg/Twist "{linear: {x: 0.2}}"
ros2 topic pub --once /cmd_vel geometry_msgs/msg/Twist "{}"      # stop
```

## Krok 7. Uruchomienie naszego interfejsu

Symulator zostaw włączony. W **drugim** terminalu:

```bash
colcon build
source install/setup.bash
ros2 run fossbot_click_control click_control
```

Otworzy się okno **FOSSBot click control** z obrazem z kamery robota:

* górna (zielonkawa) połowa – klik = jazda **do przodu** (`linear.x = +0.2`),
* dolna (czerwonawa) połowa – klik = jazda **do tyłu** (`linear.x = -0.2`),
* klik na żółtej linii, prawy przycisk myszy lub **spacja** – stop,
* **Q** / **Esc** / zamknięcie okna / `Ctrl+C` – robot staje, węzeł się wyłącza.

Na górnym pasku okna widać aktualnie wysyłaną komendę.

To samo można zrobić z menu: *Terminal → Run Task…* → `2. FOSSBot simulator`, potem
`3. click_control node`.

## Krok 7b. Wszystko jednym poleceniem (plik launch)

Zamiast kroków 6 i 7 (dwa terminale) można uruchomić symulator i nasz węzeł razem:

```bash
colcon build
source install/setup.bash
ros2 launch fossbot_click_control click_control.launch.py
```

Plik `src/fossbot_click_control/launch/click_control.launch.py` uruchamia symulator
(Gazebo + RViz) i węzeł `click_control` oraz ustawia wszystkie jego parametry. Każdy parametr
można zmienić z linii poleceń:

```bash
# wolniej, auto-stop 2 s po kliknięciu, bez RViz
ros2 launch fossbot_click_control click_control.launch.py linear_speed:=0.1 move_duration:=2.0 rviz:=false

# prawdziwy robot - bez symulatora
ros2 launch fossbot_click_control click_control.launch.py sim:=false

# lista wszystkich argumentów i wartości domyślnych
ros2 launch fossbot_click_control click_control.launch.py --show-args
```

`Ctrl+C` w terminalu z launchem zatrzymuje robota i zamyka wszystkie węzły.

## Krok 8. Sprawdzenie działania

W trzecim terminalu:

```bash
ros2 topic echo /cmd_vel                         # po kliknięciu: linear.x: 0.2 / -0.2 / 0.0
ros2 topic hz /cmd_vel                           # ok. 10 Hz
ros2 topic info /cmd_vel                         # Publisher count: 1, Subscription count: 1
ros2 topic echo /odom --field pose.pose.position # x rośnie przy jeździe do przodu
ros2 node list                                   # jest /click_control
```

Lista kontrolna do prezentacji:

- [ ] klik nad środkiem → robot w Gazebo jedzie do przodu, obraz z kamery „przybliża się”,
- [ ] klik pod środkiem → robot cofa,
- [ ] spacja / prawy przycisk → robot staje,
- [ ] `ros2 topic echo /cmd_vel` pokazuje wartości zgodne z kliknięciem,
- [ ] `rqt_graph` pokazuje `/click_control → /cmd_vel → /fossbot_sim_hw`.

Testy automatyczne pakietu:

```bash
colcon test --packages-select fossbot_click_control
colcon test-result --verbose
```

## Parametry (przykłady)

```bash
# wolniej i z automatycznym zatrzymaniem po 2 s od kliknięcia
ros2 run fossbot_click_control click_control --ros-args -p linear_speed:=0.1 -p move_duration:=2.0

# prędkość zależna od odległości kliknięcia od środka
ros2 run fossbot_click_control click_control --ros-args -p proportional_speed:=true
```

Pełna lista parametrów – `README.md` i `src/fossbot_click_control/config/click_control.yaml`.

## Prawdziwy robot (w laboratorium)

1. Postępuj według strony kursu *Connecting to real robot*: Wi-Fi `M321-Lab`, uruchom
   `fossbot-ros2-bridge` z `ROS_DOMAIN_ID=1`. **Nie uruchamiaj symulatora.**
2. W kontenerze z naszym pakietem:
   ```bash
   export ROS_DOMAIN_ID=1
   ros2 daemon stop ; ros2 daemon start
   ros2 topic list                     # powinny być /cmd_vel, /odom, /camera/image_raw
   ros2 run fossbot_click_control click_control
   # albo: ros2 launch fossbot_click_control click_control.launch.py sim:=false
   ```
   Węzeł sam wywołuje `/fossbot/enable_motors` (silniki prawdziwego robota startują wyłączone).

Na komputerach w labie (Linux) najprościej sklonować nasze repozytorium do
`FOSSBotEduSim/ws_fossbot/src/` i zbudować w kontenerze z `start_container.sh`
(patrz README, „Option A”).

## Bez VS Code (sam terminal Ubuntu)

```bash
cd "/mnt/c/Users/hades/Desktop/Studies/term 7/Robots/Project"
bash scripts/start_container.sh      # pierwszy terminal: start kontenera
colcon build && source install/setup.bash
ros2 launch fossbot_educational_description single.launch.py world:=simple_shapes.sdf
```

W drugim terminalu Ubuntu ponownie `bash scripts/start_container.sh` – otworzy się kolejna
powłoka w tym samym kontenerze – i `source install/setup.bash && ros2 run fossbot_click_control click_control`.

## Git / GitHub (wymóg projektu)

* Załóż repozytorium na GitHubie i dodaj pozostałe osoby jako współpracowników.
* Każdy autor musi mieć **więcej niż jeden commit**.
* Foldery `build/`, `install/`, `log/` są w `.gitignore` – nie commitujcie ich.
* Uzupełnijcie `maintainer` w `package.xml` / `setup.py` oraz sekcję *Authors* w `README.md`.

```bash
git init
git add .
git commit -m "Basic click-to-drive interface for FOSSBot"
git branch -M main
git remote add origin https://github.com/<login>/<repo>.git
git push -u origin main
```

## Rozwiązywanie problemów

| Problem | Rozwiązanie |
|---|---|
| `Dev Containers` nie widzi Dockera | Okno VS Code musi być połączone z WSL (zielony napis **WSL: Ubuntu-24.04**) **przed** *Reopen in Container*. Sprawdź `docker ps` w terminalu Ubuntu. |
| `permission denied ... docker.sock` | `sudo usermod -aG docker $USER`, potem `wsl --shutdown` w PowerShell. |
| `Unable to find image 'ros2_fossbot_edu'` | Obraz nie został zbudowany – krok 3. |
| Okna się nie pokazują / `cannot open display` | Na WSL: `ls /mnt/wslg/.X11-unix` musi pokazać `X0`; w PowerShell `wsl --update`, `wsl --shutdown`. Na natywnym Linuksie: `ls /tmp/.X11-unix` i uprawnienia `xhost` (skrypt robi to sam). W kontenerze: `echo $DISPLAY` → `:0` (WSL) lub `:1` (natywny). |
| Gazebo bardzo wolne / czarne okno | Uruchom z `rviz:=false`. Opcjonalnie spróbuj GPU: odkomentuj sekcje GPU w `.devcontainer/devcontainer.json` (*Dev Containers: Rebuild Container*) albo `GPU=1 bash scripts/start_container.sh`. |
| Robot nie jedzie | `ros2 topic info /cmd_vel` (musi być subskrybent `fossbot_sim_hw`); `ros2 service call /fossbot/enable_motors std_srvs/srv/SetBool "{data: true}"`; `ros2 service call /fossbot/estop std_srvs/srv/SetBool "{data: false}"`. |
| W oknie „No image on /camera/image_raw” | Symulator nie działa albo kamera jeszcze się nie uruchomiła; `ros2 topic hz /camera/image_raw`. Klikanie i tak działa. |
| `Package 'fossbot_click_control' not found` | `colcon build && source install/setup.bash` w katalogu `/workspaces/Project`. |
| Zmiany w kodzie nie działają | Po każdej zmianie: `colcon build` i ponownie uruchom węzeł. |
| `$'\r': command not found` przy skryptach | Plik ma końcówki linii Windows (CRLF). W VS Code w prawym dolnym rogu zmień `CRLF` na `LF` i zapisz. |
