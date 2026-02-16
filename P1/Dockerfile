FROM debian:trixie-slim

RUN apt-get update && apt-get install -y \
  apt-utils\
  git \
  libgmp-dev \
  libmpc-dev \
  libmpfr-dev \
  python3 \
  python3-pip \
  python3-venv \
  sudo \
  zip \
  && rm -rf /var/lib/apt/lists/*

# create venv
RUN python3 -m venv /var/venv
ENV PATH="/var/venv/bin:$PATH"

COPY requirements.txt /tmp/requirements.txt
RUN pip install -r /tmp/requirements.txt

RUN mkdir /upstream
COPY ./challenges.zip /upstream/

COPY upstream_code.zip /tmp/upstream_code.zip
RUN mkdir /upstream/P1 && cd /upstream/P1 && unzip /tmp/upstream_code.zip


# create users and allow testsystem user to run commands as root/student
RUN useradd -m -u 1000 testsystem \
  && useradd -m -u 1001 student \
  && echo 'testsystem ALL=(ALL) NOPASSWD:ALL' >> /etc/sudoers \
  && echo 'testsystem ALL=(student:student) NOPASSWD:ALL' >> /etc/sudoers \
  && echo 'Defaults env_keep += "CI_PROJECT_NAME"' >> /etc/sudoers
ENV STUDENT_USER=student

ENV STUDENT_USER=student
ENV UPSTREAM_DIRECTORY="/upstream"
ENV LANG=C.UTF-8
ENV TZ=Europe/Vienna
RUN ln -snf /usr/share/zoneinfo/$TZ /etc/localtime && echo $TZ > /etc/timezone

ARG CI_PROJECT_NAME
ENV CI_PROJECT_NAME=${CI_PROJECT_NAME}

# make environment variables permanent
RUN echo "export STUDENT_USER=student" >> /etc/environment && \
  echo "export CI_PROJECT_NAME=$CI_PROJECT_NAME" >> /etc/environment && \
  echo "export UPSTREAM_DIRECTORY=/upstream" >> /etc/environment && \
  echo "export PATH=/var/venv/bin:$PATH" >> /etc/environment && \
  echo "export LANG=C.UTF-8" >> /etc/environment && \
  echo "export TZ=Europe/Vienna" >> /etc/environment

WORKDIR /home/testsystem
USER testsystem
CMD ["/bin/bash"]
