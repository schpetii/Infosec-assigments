python3 software_license.py license-server &
sleep 0.5

echo "Starting attack script"

sleep 0.5
python3 exploit.py

trap "exit" INT TERM
trap "kill 0" EXIT