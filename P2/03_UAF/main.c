#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <time.h>
#define MAX_MSG 32
#define MAX_NAME 32

typedef struct
{
    size_t len;
    char *text;
    int alive;
} Message;

typedef struct
{
    char username[MAX_NAME];
    char *password;
    size_t pw_len;
} User;

User *current = NULL;

Message sent_messages[MAX_MSG];
Message received_messages[MAX_MSG];

char *authentification_token = NULL;
size_t authtoken_len = 0;
int is_admin = 0;

char *server_broadcast = NULL;
size_t server_broadcast_len = 0;

int sent_count = 0, recv_count = 0;

void print_flag()
{
    if (!is_admin)
    {
        printf("Access denied.\n");
        return;
    }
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
    }
    fclose(file);
}

int read_int(void)
{
    int value = 0;
    if (scanf("%d", &value) != 1)
    {
        exit(1);
    }
    int ch;
    while ((ch = getchar()) != '\n' && ch != EOF)
    {
    }
    return value;
}

void read_line_into(char *buffer, size_t buffer_size)
{
    if (!fgets(buffer, (int)buffer_size, stdin))
    {
        exit(1);
    }
    size_t length = strlen(buffer);
    if (length > 0 && buffer[length - 1] == '\n')
    {
        buffer[length - 1] = '\0';
    }
}

char *make_random_password(size_t *out_len)
{
    size_t min_length = 24;
    size_t max_length = 40;
    size_t password_length = min_length + (rand() % (max_length - min_length + 1));
    char *password = malloc(password_length + 1);
    if (!password)
        exit(1);

    for (size_t i = 0; i < password_length; i++)
    {
        int ascii_code = 33 + (rand() % 94);
        password[i] = (char)ascii_code;
    }
    password[password_length] = '\0';

    *out_len = password_length + 1;
    return password;
}

void _fetch_server_broadcast()
{
    if (server_broadcast)
    {
        free(server_broadcast);
        server_broadcast = NULL;
    }
    server_broadcast_len = authtoken_len;
    server_broadcast = malloc(server_broadcast_len);
    if (!server_broadcast)
        exit(1);
    memcpy(server_broadcast, authentification_token, server_broadcast_len);
    printf("[server] New broadcast fetched.");
}

void _register()
{
    if (!current)
    {
        current = malloc(sizeof(User));
        if (!current)
            exit(1);
    }
    printf("Choose username (max %d): ", MAX_NAME - 1);
    read_line_into(current->username, MAX_NAME);
    printf("\n");
    current->password = make_random_password(&current->pw_len);
    printf("Registration complete, your password is: %s please don't lose it (you can lose it)\n", current->password);
    printf("Username: %s\n", current->username);
}

void _send(void)
{
    if (sent_count >= MAX_MSG)
    {
        printf("Out of space.\n");
        return;
    }
    printf("Message length: ");
    int message_length = read_int();
    if (message_length <= 0 || message_length > 2048)
    {
        printf("Nope.");
        return;
    }

    char *buf = malloc((size_t)message_length + 1);
    if (!buf)
        exit(1);
    printf("Text: ");
    {
        char *tmp = malloc((size_t)message_length + 2);
        if (!tmp)
            exit(1);
        if (!fgets(tmp, message_length + 2, stdin))
            exit(1);
        size_t n = strnlen(tmp, (size_t)message_length + 1);
        tmp[n] = '\0';
        memcpy(buf, tmp, n + 1);
        free(tmp);
    }
    printf("\n");

    sent_messages[sent_count].text = buf;
    sent_messages[sent_count].len = (size_t)message_length + 1;
    sent_messages[sent_count].alive = 1;
    printf("Sent id = %d\n", sent_count);
    sent_count++;
}

void _receive(void)
{
    if (recv_count >= MAX_MSG)
    {
        printf("Out of space.");
        return;
    }
    char preset[64] = "Hi! My favorite number is ";
    char str[12];
    snprintf(str, sizeof(str), "%zu", authtoken_len);
    strcat(preset, str);
    strcat(preset, ". What is yours? ");

    size_t preset_length = strlen(preset);
    char *buf = malloc(preset_length + 1);
    if (!buf)
        exit(1);
    memcpy(buf, preset, preset_length + 1);
    received_messages[recv_count].text = buf;
    received_messages[recv_count].len = preset_length + 1;
    received_messages[recv_count].alive = 1;
    printf("Received id = %d\n", recv_count);
    recv_count++;
}

void _delete_sent(void)
{
    printf("Delete sent id: ");
    int id = read_int();
    printf("\n");
    if (id < 0 || id >= sent_count)
    {
        printf("Invalid id.\n");
        return;
    }
    if (!sent_messages[id].alive)
    {
        printf("Already deleted.\n");
        return;
    }
    free(sent_messages[id].text);
    sent_messages[id].alive = 0;
    printf("Deleted.\n");
}

void _show_history(void)
{
    printf("=== Chat History ===\n");
    printf("-- Sent --\n");
    for (int i = 0; i < sent_count; i++)
    {
        if (sent_messages[i].alive || sent_messages[i].text)
            printf("[%d] %s\n", i, sent_messages[i].text);
        else
            printf("[%d] (deleted)\n", i);
    }
    for (int i = 0; i < recv_count; i++)
    {
        if (received_messages[i].alive && received_messages[i].text)
            printf("[%d] %s\n", i, received_messages[i].text);
    }
    printf("====================\n");
}

void try_admin_login(void)
{
    char buf[256];
    printf("Admin token: ");
    read_line_into(buf, sizeof(buf));
    if (authentification_token && strcmp(buf, authentification_token) == 0)
    {
        is_admin = 1;
        printf("[+] Admin verified. (You shouldn’t have this!)");
    }
    else
    {
        printf("Nope.");
    }
}

void menu(void)
{
    int cnt = 0;
    printf("\n== Chat App ==\n");
    printf("%d) Register\n", ++cnt);
    if (current)
    {
        printf("%d) Send message\n", ++cnt);
        printf("%d) Receive message\n", ++cnt);
        printf("%d) Delete sent message\n", ++cnt);
        printf("%d) Show full history \n", ++cnt);
        printf("%d) Fetch server broadcast\n", ++cnt);
        printf("%d) Try admin login\n", ++cnt);
    }
    printf("%d) Exit\n", ++cnt);
    if (is_admin)
    {
        printf("%d) Print Flag?\n", ++cnt);
    }
    printf("> ");
}

int random_length() {
    return 24 + (rand() % (40 - 24 + 1));
}

int main(void)
{
    srand(time(NULL));
    setbuf(stdout, NULL);
    authtoken_len = random_length();
    authentification_token = make_random_password(&authtoken_len);

    printf("Welcome to mini-chat. Please register.");
    while(1)
    {
        menu();
        int c = read_int();
        switch (c)
        {
        case 1:
            _register();
            break;
        case 2:
            if (current)
                _send();
            break;
        case 3:
            if (current)
                _receive();
            break;
        case 4:
            if (current)
                _delete_sent();
            break;
        case 5:
            if (current)
                _show_history();
            break;
        case 6:

            if (current)
                _fetch_server_broadcast();
            break;
        case 7:
            if (current)
                try_admin_login();
            break;
        case 8:
            printf("bye");
            return 0;
        case 9:
            print_flag();
            break;
        default:
            break;
        }
    }
}
