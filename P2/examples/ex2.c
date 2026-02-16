#include <stdio.h>
#include <stdlib.h>
#include <string.h>

void openFlag(){
    FILE* file;
    char c = 0;
    file = fopen("flag.txt","r");
    if(file)
    {
        c = fgetc(file);
        while(c != EOF)
        {
            printf("%c",c);
            c = fgetc(file);
        }
        printf("\n");
    }
}
int main(){
    puts("I will think of a number\n");
    puts("Get it right, earn a reward\n");
    FILE *fd = fopen("/dev/urandom", "r");
    long long int number;
    fread(&number, sizeof(long long int), 1, fd);
    fclose(fd);
    //printf("%lld\n",number);
    char input[32];
    long long int guess = -1;
    for(int it = 0; it < 2; it++)
    {
        fgets(input, 31, stdin);
        printf("You guessed: ");
        printf(input);
        printf("\n");
        guess = atoll(input);
        printf("%lld\n",guess);
        if(guess == number)
        {
            printf("Congratulations!\n");
            openFlag();
            exit(0);
        }
    }
    printf("Better luck next time!");
    return 0;
}