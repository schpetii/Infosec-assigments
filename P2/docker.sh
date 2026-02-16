#!/usr/bin/env bash


declare -A COLOR=(
  ["BLACK"]='\033[0;30m'
  ["DARK_GRAY"]='\033[1;30m'
  ["RED"]='\033[0;31m'
  ["LIGHT_RED"]='\033[1;31m'
  ["GREEN"]='\033[0;32m'
  ["LIGHT_GREEN"]='\033[1;32m'
  ["BROWN_ORANGE"]='\033[0;33m'
  ["YELLOW"]='\033[1;33m'
  ["BLUE"]='\033[0;34m'
  ["LIGHT_BLUE"]='\033[1;34m'
  ["PURPLE"]='\033[0;35m'
  ["LIGHT_PURPLE"]='\033[1;35m'
  ["CYAN"]='\033[0;36m'
  ["LIGHT_CYAN"]='\033[1;36m'
  ["LIGHT_GRAY"]='\033[0;37m'
  ["WHITE"]='\033[1;37m'
)
NO_COLOR='\033[0m'

function debug {
  COL=${COLOR[$1]}
  if [[ ! -z "$COL" ]]; then
    printf "${COL}$2${NO_COLOR}\n"
  else
    printf "$2\n"
  fi
}

function debug_info {
  debug $1 "[INFO] $2"
}

function debug_fail {
  debug "RED" "[FAIL] $1"
}

EXPLOIT_DIR_SRC="${PWD}/"
EXPLOIT_DIR_DST="/mnt/host"
EXPLOIT_VOLATILE_DIR="/tmp/app"
# Use this when running on an Apple M1 or similar
#DOCKER="docker --platform=linux/amd64"
DOCKER="docker"
DIMG="infosec-2025-p2-student"

function docker_image_exists {
  debug_info "GREEN" "Check whether docker image exists"
  $DOCKER run --rm -t $DIMG /usr/bin/whoami &> /dev/null
  if [[ "$?" -ne "0" ]];
  then
    debug_info "LIGHT_RED" "Docker image does not exists"
    return 1
  else
    debug_info "GREEN" "Docker image exists"
    return 0
  fi
}

function build_image {
  ret_val=0
  debug_info "GREEN" "Trying to build Docker image"
  remote_url=$(git config --get remote.origin.url)
  CI_PROJECT_NAME=${CI_PROJECT_NAME:-$(basename $remote_url .git)}
  USERID=$(id -u)
  docker build --build-arg CI_PROJECT_NAME="$CI_PROJECT_NAME" --build-arg STANDARD_UID=$USERID -t $DIMG ./Container
  ret_val=$?
  if [[ "$ret_val" -ne "0" ]];
  then
    debug_fail "Could not build docker image!"
  else
    debug_info "GREEN" "Successfully built Docker image"
    docker image inspect $DIMG | grep Created || ret_val=$?
  fi
  debug_info "GREEN" "Trying to run Docker image"
  docker run --rm -t $DIMG /usr/bin/whoami &> /dev/null || ret_val=$?
  if [[ "$ret_val" -ne "0" ]];
  then
    debug_fail "Could not run docker image $DIMG"
  else
    debug_info "GREEN" "Successfully ran Docker image:"
    docker image inspect $DIMG | grep Created || ret_val=$?
  fi
  return $ret_val
}


function test {
  debug_info "GREEN" "run docker image"
  CMD="mkdir -p $EXPLOIT_VOLATILE_DIR; cp -r $EXPLOIT_DIR_DST/* $EXPLOIT_VOLATILE_DIR; cd $EXPLOIT_VOLATILE_DIR; "
  CMD+="export STUDENT_CODE_PATH=$EXPLOIT_VOLATILE_DIR && "
  if [[ "$#" -eq "0" ]]
  then
    CMD+="python3 tests.py; "
  else
    CMD+="python3 tests.py -k $1;"
  fi
  $DOCKER run \
    -e "TERM=xterm-256color"\
    -v "$EXPLOIT_DIR_SRC:$EXPLOIT_DIR_DST:Z" \
    --env="DISPLAY" \
    --volume="/tmp/.X11-unix:/tmp/.X11-unix:rw" \
    --rm \
    -it $DIMG \
    sh -c "$CMD"
}

function interactive {
  debug_info "GREEN" "run docker image"
  CMD="mkdir -p $EXPLOIT_VOLATILE_DIR; cp -r $EXPLOIT_DIR_DST/* $EXPLOIT_VOLATILE_DIR; cd $EXPLOIT_VOLATILE_DIR; "
  CMD+="permissions.sh; "
  CMD+="bash; "
  $DOCKER run \
    -e "TERM=xterm-256color"\
    --env="DISPLAY" \
    --volume="/tmp/.X11-unix:/tmp/.X11-unix:rw" \
    -v "$EXPLOIT_DIR_SRC:$EXPLOIT_DIR_DST:Z" \
    --rm \
    -it $DIMG \
    sh -c "$CMD"
}


function print_usage {
  debug_info "LIGHT_BLUE" "Usage:"
  debug_info "LIGHT_BLUE" "  $0 build"
  debug_info "LIGHT_BLUE" "  $0 test"
  debug_info "LIGHT_BLUE" "  $0 interactive"
  debug_info "LIGHT_BLUE" "  $0 help"
  debug_info "LIGHT_BLUE" "  $0 clean"
}

function print_info {
  debug_info "YELLOW" "1. All files in /tmp/app are volatile."
  debug_info "YELLOW" "2. $EXPLOIT_DIR_SRC is mounted"
  debug_info "YELLOW" "   in $EXPLOIT_DIR_DST. Changes are permanent."
  debug_info "YELLOW" "3. Currently you are user testsystem. If you want"
  debug_info "YELLOW" "   to execute an exploit you need to change to user"
  debug_info "YELLOW" "   student (execute sudo su student)."
  debug_info "YELLOW" "4. To start a hacklet just call python exploit.py."
  debug_info "YELLOW" "5. To copy/paste in tmux first mark the text you want to copy with your mouse"
  debug_info "YELLOW" "   Then press ctrl+b followed by v to paste the selected text."
}

if [[ $(id -u) -eq "0" ]];
then
  debug_fail "There is NO situation in which you need to run this script as the root user!\nStop messing up your system."
  exit 1
fi

if [[ "$#" -eq "0" || "$1" == "help" ]];
then
  print_usage
elif [[ "$1" == "test" ]];
then
  if [[ "$#" -eq "2" ]]
  then
    test $2
  else
    test
  fi
elif [[ "$1" == "build" ]]
then
  build_image &&\
  print_info
elif [[ "$1" == "interactive" ]]
then
  print_info &&\
  interactive
elif [[ "$1" == "clean" ]]
then
  docker ps -a -q --filter ancestor=$DIMG:latest | xargs -r docker rm -f && docker rmi $DIMG:latest
else
  debug_fail "Unkown command"
  exit 1
fi
