#!/usr/bin/env bash

# 1. run crontab
crontab /code/crontab.conf
/usr/sbin/crond -f -b -l 8

pip install -r requirements.txt || true
python manage.py migrate || true
python manage.py collectstatic --noinput || true

# 2. run worker
django_run_worker() {
  JOB="$1"
  while :
  do
    echo "Start $JOB"
    python manage.py $JOB
    sleep 10
  done
}

# python manage.py data_initial &

django_run_worker run_worker &