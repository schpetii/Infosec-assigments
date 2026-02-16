.PHONY: demo1
demo1:
	gcc -static -o ex1 ex1.c -ggdb -O0 -fno-stack-protector
demo1_1:
	gcc -static -o ex1_1 ex1_1.c -ggdb -O0 -fstack-protector-all
demo2:
	gcc -static -o ex2 ex2.c -ggdb -O0

demo3:
	gcc -static -o ex3 ex3.c -ggdb -O0 -fno-stack-protector -g


docker:
	docker run  -e "TERM=xterm-256color" -v "$(PWD):/mnt" --rm -it extgit.iaik.tugraz.at:8443/sase/practicals/docker:ssd2023-infosec sh -c "cd /mnt; bash"

