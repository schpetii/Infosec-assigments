#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <sys/types.h>
#include <time.h>
#include <sys/random.h>
#include <unistd.h>
#include <ctype.h>

char flag[64];
int balance = 10;
char user_pin[10] = {0};
char username[32] = {0};

void readNumber(int *number)
{
  scanf("%d", number);
  int c;
  while ((c = getchar()) != '\n' && c != EOF)
    continue;
}

void readInput(char *target_buffer, int size)
{
  int i = read(0, target_buffer, size);
  target_buffer[i] = '\0';
}

void win_()
{
  FILE *flag_file = fopen("flag.txt", "r");
  if (flag_file == NULL)
  {
    printf("Flag file is missing!\n");
    return;
  }
  fread(flag, 1, sizeof(flag), flag_file);
  fclose(flag_file);
  flag_file = NULL;
  printf("Congratulations! You have beaten the house!\n");
}

void slots()
{
  int bet = 0;
  printf("Enter your bet amount: \n");
  readNumber(&bet);

  if (bet > balance)
  {
    printf("You don't have enough money!\n");
    return;
  }

  if (bet <= 0)
  {
    printf("Invalid bet amount!\n");
    return;
  }

  printf("Spinning the slots for %d credits...\n", bet);

  int r1 = rand() % 10;
  int r2 = rand() % 10;
  int r3 = rand() % 10;
  char symbols[10] = {'0', '1', '2', '3', '4', '5', '6', '7', '8', '9'};

  printf("[ %c | %c | %c ]\n", symbols[r1], symbols[r2], symbols[r3]);

  if (r1 == r2 && r2 == r3)
  {
    if (r1 == 7)
    {
      printf("JACKPOT! Triple 7!\n");
    }

    int win_amount = r1 == 7 ? bet * 20 : bet * 5;
    balance += win_amount;
    printf("Triple match! You win %d credits!\n", win_amount);
  }
  else if (r1 == r2 || r2 == r3 || r1 == r3)
  {
    int win_amount = bet * 2;
    balance += win_amount;
    printf("Two of a kind! You win %d credits!\n", win_amount);
  }
  else
  {
    balance -= bet;
    printf("No match. You lost %d credits.\n", bet);
  }
}

void roulette()
{
  int bet = 0;
  printf("Enter your bet amount: \n");
  readNumber(&bet);

  if (bet > balance)
  {
    printf("You don't have enough money!\n");
    return;
  }

  if (bet <= 0)
  {
    printf("Invalid bet amount!\n");
    return;
  }

  char input[128] = {0};
  printf("Enter your bet (a number 0-36, or 'red'/'black', or 'odd'/'even'): \n");

  printf("Betting on: ");
  readInput(input, sizeof(input) - 1);
  printf(input);

  int len = strlen(input);
  while (len > 0 && isspace((unsigned char)input[len - 1]))
    input[--len] = '\0';

  int start = 0;
  while (input[start] && isspace((unsigned char)input[start]))
    start++;

  char target[128] = {0};
  if (start > 0)
    memmove(target, input + start, len - start + 1);
  else
    strncpy(target, input, sizeof(target) - 1);

  for (int i = 0; target[i]; i++)
    target[i] = tolower((unsigned char)target[i]);

  char *endptr = NULL;
  long chosen_number = strtol(target, &endptr, 10);

  printf("Spinning the wheel...\n");
  int spin = rand() % 37;
  printf("The ball landed on: %d\n", spin);

  int spin_color = 0;
  if (spin == 0)
    spin_color = 0;
  else if (spin % 2 == 1)
    spin_color = 1;
  else
    spin_color = 2;

  int won = 0;
  int payout_multiplier = 0;

  if (endptr != target && *endptr == '\0')
  {
    if (chosen_number < 0 || chosen_number > 36)
    {
      printf("Invalid number choice!\n");
      return;
    }

    if ((int)chosen_number == spin)
    {
      won = 1;
      payout_multiplier = 35;
    }
  }
  else
  {
    if (strcmp(target, "red") == 0)
    {
      if (spin != 0 && spin_color == 1)
      {
        won = 1;
        payout_multiplier = 1;
      }
    }
    else if (strcmp(target, "black") == 0)
    {
      if (spin != 0 && spin_color == 2)
      {
        won = 1;
        payout_multiplier = 1;
      }
    }
    else if (strcmp(target, "odd") == 0)
    {
      if (spin != 0 && (spin % 2 == 1))
      {
        won = 1;
        payout_multiplier = 1;
      }
    }
    else if (strcmp(target, "even") == 0)
    {
      if (spin != 0 && (spin % 2 == 0))
      {
        won = 1;
        payout_multiplier = 1;
      }
    }
    else
    {
      printf("Unrecognized bet target: %s\n", target);
      return;
    }
  }

  if (won)
  {
    int win_amount = bet * payout_multiplier;
    balance += win_amount;
    printf("You won! Payout: %d credits.\n", win_amount);
  }
  else
  {
    balance -= bet;
    printf("You lost %d credits.\n", bet);
  }
}

void win()
{
  printf("The house always wins...\n");
}

void *handlers[4];

void gamble()
{
  while (1)
  {
    printf("\n");
    printf("====================================\n");
    printf("\n");
    printf("Your balance is: %d\n", balance);
    printf("What do you want to do?\n");
    printf("1. Slot machines\n");
    printf("2. Roulette\n");
    printf("3. Win\n");
    printf("4. Exit\n");

    int choice = 0;
    readNumber(&choice);

    if (choice < 1 || choice > 4)
    {
      printf("Invalid choice!\n");
      continue;
    }

    choice--;
    void (*handler)() = handlers[choice];
    handler();

    if (balance <= 0)
    {
      printf("You are out of money!\n");
      printf("Please get off the premises or you will be escorted out by security.\n");
      exit(0);
    }
  }
}

int main()
{
  setvbuf(stdout, NULL, _IONBF, 0);
  setvbuf(stdin, NULL, _IONBF, 0);
  setvbuf(stderr, NULL, _IONBF, 0);

  handlers[0] = slots;
  handlers[1] = roulette;
  handlers[2] = win;
  handlers[3] = exit;

  char vip_pin[8] = {0};
  unsigned int seed = 0;
  getrandom(&seed, sizeof(seed), 0);
  srand(seed);
  seed = 0;

  for (int i = 0; i < 8; i++)
  {
    vip_pin[i] = rand() % 10 + '0';
  }

  printf("Welcome to Las Vegas!\n");
  printf("Please enter your username: ");
  fgets(username, sizeof(username) - 1, stdin);

  printf("Welcome: ");
  printf(username);

  printf("Please enter your pin: ");
  fgets(user_pin, sizeof(user_pin) - 1, stdin);
  user_pin[8] = 0;

  if (!memcmp(vip_pin, user_pin, 8))
  {
    printf("You are a VIP player!\n");

    gamble();
  }
  else
  {
    printf("You are not allowed to gamble!\nHave you tried to apply for a player card at the Horseshoe Casino or other Caesar Entertainment places?\n");
  }

  return 0;
}
