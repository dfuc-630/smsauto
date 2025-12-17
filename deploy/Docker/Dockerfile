FROM registry.hub.avtvn.com/lib/django-app:20250822_01

WORKDIR /app
COPY ./requirement.txt .
RUN pip install -r  ./requirement.txt && pip cache purge
# registry.hub.avtvn.com/smsauto/django-be:20250919

WORKDIR /code