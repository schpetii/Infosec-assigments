#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

// Why is this even here?!
void win()
{
    FILE *file;
    char c = 0;
    file = fopen("flag.txt", "r");
    if (file)
    {
        c = fgetc(file);
        while (c != EOF)
        {
            printf("%c", c);
            c = fgetc(file);
        }
        printf("\n");
        fflush(stdout);
    }
    fclose(file);
    exit(0);
}

void printWelcomeMessage()
{
    puts("   ____                    ____                       __             _    ");
    puts("  / __/_ _____  ___ ____  / __/__ ______ _________   / /  ___  ___ _(_)__ ");
    puts(" _\\ \\/ // / _ \\/ -_) __/ _\\ \\/ -_) __/ // / __/ -_) / /__/ _ \\/ _ `/ / _ \\");
    puts("/___/\\_,_/ .__/\\__/_/   /___/\\__/\\__/\\_,_/_/  \\__/ /____/\\___/\\_, /_/_//_/");
    puts("        /_/                                                  /___/        ");
}

void readInput(char *target_buffer, int size)
{
    int i = read(0, target_buffer, size);
    target_buffer[i] = '\0';
}

unsigned int global_magic_number = 0;

unsigned int djb2_hash(const char *s)
{
    unsigned int h = 5381;
    unsigned char c;
    while ((c = (unsigned char)*s++))
    {
        h = ((h << 5) + h) + c; // h * 33 + c
    }
    return h;
}

int main()
{
    volatile struct
    {
        char password[050];
        char username[010];
        unsigned int magic_number;
    } frame;

    global_magic_number = time(NULL) ^ 0xDEADBEEF;
    frame.magic_number = global_magic_number;

    printWelcomeMessage();

    puts("Username:");
    readInput(frame.username, 010);

    puts("Password:");
    readInput(frame.password, 0x50);

    if (!strcmp(frame.username, "admin") && djb2_hash(frame.password) == 177670 && frame.magic_number == global_magic_number)
    {
        puts("Welcome, admin!");
        return 0;
    }
    else
    {
        puts("Invalid credentials! This website is in construction. Only admins can access it.");
        exit(0);
    }
    return 0;
}
