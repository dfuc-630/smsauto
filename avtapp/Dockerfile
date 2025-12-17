
FROM python:3.8.5-alpine
  
RUN apk add --no-cache mariadb-connector-c-dev
RUN apk update
RUN apk add gcc linux-headers musl-dev python3 python3-dev mariadb-dev build-base
RUN python3 -m pip install --upgrade setuptools wheel pip || true
RUN pip3 install mysqlclient

RUN apk add netcat-openbsd

RUN apk add -u zlib-dev jpeg-dev gcc musl-dev

RUN apk add libreoffice
RUN apk --no-cache add msttcorefonts-installer fontconfig && \
    update-ms-fonts && \
    fc-cache -f

# RUN apk add ttf-mscorefonts

RUN apk add curl
RUN apk add gcc
RUN curl -sSf https://sh.rustup.rs -o rustup-init.sh
RUN sh rustup-init.sh -y
RUN source $HOME/.cargo/env

RUN apk add netcat-openbsd

RUN apk add -u zlib-dev jpeg-dev gcc musl-dev

RUN apk add libffi-dev

COPY ./webapp /app
WORKDIR /app

RUN sh -c "source $HOME/.cargo/env && pip install -r requirements.txt" || true

WORKDIR /code
