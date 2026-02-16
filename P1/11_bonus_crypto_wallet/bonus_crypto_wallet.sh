python3 bonus_crypto_wallet.py r &
sleep 0.5

echo "Starting attack script"
python3 exploit.py

trap "exit" INT TERM
trap "kill 0" EXIT
