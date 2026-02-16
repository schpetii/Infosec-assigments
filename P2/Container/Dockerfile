FROM --platform=linux/amd64 debian:trixie-slim
ENV LANG=C.UTF-8
ENV TZ=Europe/Vienna
RUN ln -snf /usr/share/zoneinfo/$TZ /etc/localtime && echo $TZ > /etc/timezone
# Install required packages
RUN apt-get update && apt-get install -y \
  apt-utils\
  build-essential \
  curl \
  gdb \
  git \
  libgmp-dev \
  libmpc-dev \
  libmpfr-dev \
  nano \
  python3 \
  python3-pip \
  python3-tk \
  python3-venv \
  rustc\
  screen\
  sudo \
  tmux\
  vim \
  wget \
  zip \
  && rm -rf /var/lib/apt/lists/*

# create venv
RUN python3 -m venv /var/venv
ENV PATH="/var/venv/bin:$PATH"
# Install python packages
COPY requirements.txt /tmp
RUN pip install -r /tmp/requirements.txt



#Copy original main.elf files to upstream folder
RUN mkdir /upstream
RUN mkdir /upstream/P2
#COPY upstream.zip /tmp
#RUN cd /upstream/P2 && unzip /tmp/upstream.zip
#RUN --mount=type=bind,source=upstream.zip,target=/mnt/upstream.zip\ 
# cd /upstream/P2 && unzip /mnt/upstream.zip


#Files for managing the runner and publishing results


# Set env and timezone 
ENV UPSTREAM_DIRECTORY=/upstream
ENV LANG=C.UTF-8
ENV TZ=Europe/Vienna
RUN ln -snf /usr/share/zoneinfo/$TZ /etc/localtime && echo $TZ > /etc/timezone

ARG STANDARD_UID=1000

# make environment variables permanent
RUN echo "export STUDENT_USER=student" >> /etc/profile.d/env.sh && \
#  echo "export CI_PROJECT_NAME=$CI_PROJECT_NAME" >> /etc/profile.d/env.sh && \
  echo "export UPSTREAM_DIRECTORY=/upstream" >> /etc/profile.d/env.sh && \
  echo "export PATH=/var/venv/bin:$PATH" >> /etc/profile.d/env.sh && \
  echo "export SHELL=/bin/bash" >> /etc/profile.d/env.sh && \
  echo "export LANG=C.UTF-8" >> /etc/profile.d/env.sh && \
  echo "export TZ=Europe/Vienna" >> /etc/profile.d/env.sh

# create users and allow testsystem user to run commands as root and student
RUN useradd -m -u ${STANDARD_UID} testsystem \
&& echo 'testsystem ALL=(ALL) NOPASSWD:ALL' >> /etc/sudoers \
&& echo 'testsystem ALL=(student:student) NOPASSWD:ALL' >> /etc/sudoers \
&& echo 'Defaults env_keep += "PATH"' >> /etc/sudoers \
&& chsh -s /bin/bash root \
&& chsh -s /bin/bash testsystem \
&& useradd -m -u $(($STANDARD_UID+1)) student \
&& chsh -s /bin/bash student \
&& echo "source /etc/profile.d/env.sh" >> /home/student/.bashrc \
&& echo "source /etc/profile.d/env.sh" >> /home/student/.profile

USER testsystem
ENV STUDENT_USER=student
WORKDIR /home/testsystem


# Install pwndbg for testsystem user
RUN git clone https://github.com/pwndbg/pwndbg && cd pwndbg && ./setup.sh

# Setup tmux config
COPY tmux.conf ./.tmux.conf
RUN git clone https://github.com/tmux-plugins/tpm ~/.tmux/plugins/tpm \
&& ~/.tmux/plugins/tpm/bin/install_plugins \
&& ~/.tmux/plugins/tpm/bin/update_plugins all

USER root

COPY ./permissions.sh /bin/
RUN chmod +x /bin/permissions.sh

USER testsystem




CMD ["/bin/bash"]
