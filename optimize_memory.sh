#\!/bin/bash
echo '🔧 Optymalizacja pamięci...'

# 1. Restart Flask z mniejszą liczbą workerów
echo '1. Zmniejszam workery gunicorn z 2 na 1...'
systemctl stop faktury-app
sed -i 's/--workers 2/--workers 1/' /etc/systemd/system/faktury-app.service
systemctl daemon-reload
systemctl start faktury-app

# 2. Wyczyść cache
echo '2. Czyszczę cache systemowy...'
sync && echo 3 > /proc/sys/vm/drop_caches

# 3. Pokaż stan
echo '3. Stan pamięci po optymalizacji:'
free -h
