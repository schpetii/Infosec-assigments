#define _GNU_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <unistd.h>


#define MAX_USERS 10
#define MAX_MESSAGES 20

typedef struct
{
    char username[32];
    uint32_t user_id;
    void (*print_info)(char *);
    char userdata[32];
} User;

typedef struct
{
    char content[64];
    uint32_t length;
    User *author;
} Message;

User *users[MAX_USERS];
Message *messages[MAX_MESSAGES];
int user_count = 0;
int message_count = 0;

void create_user(char *username)
{
    if (user_count >= MAX_USERS)
    {
        printf("Maximum users reached!\n");
        return;
    }

    uint32_t len = strlen(username);
    uint32_t alloc_size = len + 1;

    User *new_user = (User *)malloc(sizeof(User));
    if (!new_user)
    {
        printf("Allocation failed!\n");
        return;
    }

    strncpy(new_user->username, username, sizeof(new_user->username) - 1);
    new_user->username[sizeof(new_user->username) - 1] = '\0';
    new_user->user_id = user_count;
    new_user->print_info = (void (*)(char *))printf;

    users[user_count++] = new_user;
    printf("User created: %s (ID: %u)\n", new_user->username, new_user->user_id);
}

void delete_user(int index)
{
    if (index < 0 || index >= user_count || !users[index])
    {
        printf("Invalid user index!\n");
        return;
    }
    free(users[index]);
    printf("User %d deleted.\n", index);
}

void call_user_info(int index)
{
    if (index < 0 || index >= MAX_USERS)
    {
        printf("Invalid user index!\n");
        return;
    }

    if (users[index])
    {
        users[index]->print_info(users[index]->username);
    }
    else
    {
        printf("User not found!\n");
    }
}

void view_messages(int start_index, int count)
{
    printf("\n=== Viewing Messages ===\n");

    uint8_t count_check = (uint8_t)count;

    if (start_index < 0 || start_index >= MAX_MESSAGES)
    {
        printf("Invalid start index!\n");
        return;
    }

    if (count_check > MAX_MESSAGES)
    {
        printf("Count too large! Maximum is %d\n", MAX_MESSAGES);
        return;
    }

    printf("Reading %d messages ...\n", count);

    for (int i = start_index; i < start_index + count; i++)
    {
        if (i >= 0 && i < MAX_MESSAGES)
        {
            if (messages[i])
            {
                printf("Message %d: by %s:\n",
                       i, messages[i]->author ? messages[i]->author->username : "unknown");
                fwrite(messages[i]->content, 1, messages[i]->length, stdout);
                printf("\n\n");
            }
            else
            {
                printf("Message %d: [empty]\n", i);
            }
        }
    }
}

void create_message(int author_id)
{
    if (message_count >= MAX_MESSAGES)
    {
        printf("Maximum messages reached!\n");
        return;
    }

    Message *msg = (Message *)malloc(sizeof(Message));
    if (!msg)
    {
        printf("Allocation failed!\n");
        return;
    }

    printf("Enter message content: ");
    int len = read(0, msg->content, sizeof(msg->content) - 1);

    msg->content[sizeof(msg->content) - 1] = '\0';
    msg->length = len;

    if (author_id >= 0 && author_id < MAX_USERS && users[author_id])
    {
        msg->author = users[author_id];
    }
    else
    {
        msg->author = NULL;
    }

    messages[message_count++] = msg;
    printf("Message created (ID: %d)\n", message_count - 1);
}

void delete_message(int index)
{
    if (index < 0 || index >= message_count || !messages[index])
    {
        printf("Invalid message index!\n");
        return;
    }
    free(messages[index]);
    printf("Message %d deleted.\n", index);
}

void print_menu()
{
    printf("1. Create user\n");
    printf("2. Delete user\n");
    printf("3. View user info\n");
    printf("4. Create message\n");
    printf("5. View messages\n");
    printf("6. Delete message\n"); // Added delete message option
    printf("7. Exit\n");           // Updated exit option to 7
    printf("Choice: ");
}

int main()
{
    setvbuf(stdout, NULL, _IONBF, 0);
    setvbuf(stderr, NULL, _IONBF, 0);
    size_t gid = getegid();
    setresgid(gid,gid,gid);
    printf("Hello: ");
    system("whoami");
    printf("\n");

    char input[256];
    int choice, index, count, author_id;

    while (1)
    {
        print_menu();
        if (scanf("%d", &choice) != 1)
        {
            while (getchar() != '\n')
                ;
            continue;
        }
        while (getchar() != '\n')
            ;

        switch (choice)
        {
        case 1:
            printf("Enter username: ");
            if (fgets(input, sizeof(input), stdin))
            {
                input[strcspn(input, "\n")] = 0;
                create_user(input);
            }
            break;

        case 2:
            printf("Enter user index to delete: ");
            scanf("%d", &index);
            while (getchar() != '\n')
                ;
            delete_user(index);
            break;

        case 3:
            printf("Enter user index to view: ");
            scanf("%d", &index);
            while (getchar() != '\n')
                ;
            call_user_info(index);
            break;

        case 4:
            printf("Enter author user ID: ");
            scanf("%d", &author_id);
            while (getchar() != '\n')
                ;
            create_message(author_id);

            break;

        case 5:
            printf("Enter start index: ");
            scanf("%d", &index);
            printf("Enter count: ");
            scanf("%d", &count);
            while (getchar() != '\n')
                ;
            view_messages(index, count);
            break;

        case 6:
            printf("Enter message index to delete: ");
            scanf("%d", &index);
            while (getchar() != '\n')
                ;
            delete_message(index);
            break;

        case 7:
            printf("Exiting...\n");
            return 0;

        default:
            printf("Invalid choice!\n");
        }
    }

    return 0;
}