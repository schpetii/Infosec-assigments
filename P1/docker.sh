#!/usr/bin/env bash

set -eu

EXPLOIT_DIR_SRC="$(dirname "$(readlink -f "$0")")"
EXPLOIT_DIR_DST="/mnt/host"
EXPLOIT_VOLATILE_DIR="/tmp/app"
# Use this when running on an Apple M1 or similar
#DOCKER="docker --platform=linux/amd64"
DOCKER="docker"

DIMG="infosec-2025-p1"

# colors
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
  debug_info "GREEN" "Building Docker image"

  remote_url=$(git config --get remote.origin.url)
  CI_PROJECT_NAME=${CI_PROJECT_NAME:-$(basename $remote_url .git)}

  $DOCKER build --build-arg CI_PROJECT_NAME="$CI_PROJECT_NAME" -t $DIMG .
  debug_info "GREEN" "Trying to run Docker image"
  $DOCKER run --rm -t $DIMG /usr/bin/whoami &> /dev/null || ret_val=$?
  if [[ "$ret_val" -ne "0" ]];
  then
    debug_fail "Could not build docker image"
  else
    debug_info "GREEN" "Successfully updated Docker image:"
    $DOCKER image inspect $DIMG | grep Created || ret_val=$?
  fi
  return $ret_val
}


function docker_update {
  build_image
  ret_value="$?"
  if [[ "$ret_value" -ne "0" ]]
  then
    debug_fail "return value was $ret_value"
    exit $ret_value
  fi
}

function docker_build {
  docker_image_exists
  if [[ "$?" -ne "0" ]]
  then
    docker_update
  fi
}

function test {
  debug_info "GREEN" "run docker image"
  CMD="mkdir -p $EXPLOIT_VOLATILE_DIR && cp -r $EXPLOIT_DIR_DST/* $EXPLOIT_VOLATILE_DIR && cd $EXPLOIT_VOLATILE_DIR && unzip -qo /upstream/challenges.zip && chmod -R o-w . && find . -name 'secrets' -exec chmod -R go-rwx {} \; &&"
  CMD+="export STUDENT_CODE_PATH=$EXPLOIT_VOLATILE_DIR &&"
  CMD+="python3 /upstream/P1/tests.py --tb=short -p no:cacheprovider; "
  $DOCKER run \
    -e "TERM=xterm-256color"\
    -v "$EXPLOIT_DIR_SRC:$EXPLOIT_DIR_DST" \
    --rm \
    -it $DIMG \
    sh -c "$CMD"
}

function interactive {
  debug_info "GREEN" "run docker image"
  CMD="mkdir -p $EXPLOIT_VOLATILE_DIR && cp -r $EXPLOIT_DIR_DST/* $EXPLOIT_VOLATILE_DIR && cd $EXPLOIT_VOLATILE_DIR && unzip -qo /upstream/challenges.zip && chmod -R o-w . && find . -name 'secrets' -exec chmod -R go-rwx {} \; &&"
  # CMD+="export STUDENT_CODE_PATH=$EXPLOIT_VOLATILE_DIR &&"
  CMD+="bash; "
  $DOCKER run \
    -e "TERM=xterm-256color"\
    -v "$EXPLOIT_DIR_SRC:$EXPLOIT_DIR_DST" \
    --rm \
    -it $DIMG \
    sh -c "$CMD"
}

function print_usage {
  debug_info "LIGHT_BLUE" "Usage:"
  # debug_info "LIGHT_BLUE" "  $0 run <dir>"
  debug_info "LIGHT_BLUE" "  $0 test"
  debug_info "LIGHT_BLUE" "  $0 interactive"
  debug_info "LIGHT_BLUE" "  $0 help"
  debug_info "LIGHT_BLUE" "  $0 update"
}

function print_info {
  debug_info "YELLOW" "1. All files in /tmp/app are volatile."
  debug_info "YELLOW" "2. $EXPLOIT_DIR_SRC is mounted"
  debug_info "YELLOW" "   in /mnt/host. Changes are permanent"
  debug_info "YELLOW" "   and synced to your host machine."
  debug_info "YELLOW" "3. Currently you are user testsystem. If you want"
  debug_info "YELLOW" "   to execute an exploit you need to change to the student user"
  debug_info "YELLOW" "   exploit (use \"./tests.py\" or run \"sudo -u student -i\")."
  debug_info "YELLOW" "4. To thest your implementation  use ./tests.py."
}

if [[ "$#" -eq "0" || "$1" == "help" ]];
then
  print_usage
elif [[ "$1" == "update" ]];
then
  docker_update
elif [[ "$1" == "test" ]]
then
  docker_build &&\
  print_info &&\
  test
elif [[ "$1" == "interactive" ]]
then
  docker_build &&\
  print_info &&\
  interactive
else
  debug_fail "Unkown command"
  exit 1
fi
