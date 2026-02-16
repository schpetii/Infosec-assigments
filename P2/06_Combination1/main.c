#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <sys/random.h>
#include <unistd.h>

void readInput(char *target_buffer, unsigned int size)
{
  int c;
  unsigned int i = read(0, target_buffer, size - 1);
  if (target_buffer[i - 1] == '\n')
    i--;
  target_buffer[i] = '\0';
  if (i < size)
    target_buffer[i] = '\0';
  else
    target_buffer[size - 1] = '\0';
}

struct string_t
{
  char opt;
  int size;
  union
  {
    char *ptr;
    char buf[1000];
  } data;
};

struct string_t *reports = NULL;
int report_count = 0;
size_t reports_capacity = 0;

int main()
{
  setvbuf(stdout, NULL, _IONBF, 0);
  setvbuf(stdin, NULL, _IONBF, 0);
  setvbuf(stderr, NULL, _IONBF, 0);
  while (1)
  {
    printf("\n");
    printf("1. Create a new report\n");
    printf("2. View reports\n");
    printf("3. Quit\n");

    char buffer[64];
    memset(buffer, 0, sizeof(buffer));
    puts("Enter a command:");
    readInput(buffer, sizeof(buffer));

    if (strcmp(buffer, "1") == 0)
    {
      if ((size_t)report_count >= reports_capacity)
      {
        size_t new_cap = reports_capacity ? reports_capacity * 2 : 4;
        struct string_t *new_reports = realloc(reports, new_cap * sizeof(*new_reports));
        if (!new_reports)
        {
          puts("Failed to expand report storage.");
          continue;
        }
        if (new_cap > reports_capacity)
        {
          memset(new_reports + reports_capacity, 0, (new_cap - reports_capacity) * sizeof(*new_reports));
        }
        reports = new_reports;
        reports_capacity = new_cap;
      }

      puts("How long is the report?");
      char report_length[64];
      readInput(report_length, sizeof(report_length));
      long length = atol(report_length);
      if (length <= 0)
      {
        puts("Invalid report length.");
        continue;
      }

      if (length > 10 * 1024 * 1024) // 10 MB limit
      {
        puts("Requested report too large.");
        continue;
      }

      const int title_overhead = 64*2;

      char *report = malloc((size_t)length + 1 + title_overhead);
      if (!report)
      {
        puts("Allocation failed.");
        continue;
      }

      length += title_overhead;

      memset(report, 0, (size_t)length + 1);

      char title[title_overhead];
      memset(title, 0, sizeof(title));
      puts("Enter the title of the report:");
      readInput(title, sizeof(title));

      sprintf(report, title);
      strcat(report, ": ");

      size_t written = strlen(report);

      size_t remaining = (written > (size_t)length) ? 0 : (size_t)length - written;
      if (remaining > 0)
      {
        puts("Enter the report:");
        readInput(report + written, (unsigned int)remaining + 1);
      }

      printf("Thanks for submitting your report!\n");

      if ((size_t)length < sizeof(reports[report_count].data.buf))
      {
        reports[report_count].opt = 1;
        reports[report_count].size = (int)strlen(report);
        memset(reports[report_count].data.buf, 0, sizeof(reports[report_count].data.buf));
        memcpy(reports[report_count].data.buf, report, reports[report_count].size + 1);
        free(report);
      }
      else
      {
        reports[report_count].opt = 0;
        reports[report_count].size = (int)strlen(report);
        reports[report_count].data.ptr = malloc((size_t)reports[report_count].size + 1);
        if (!reports[report_count].data.ptr)
        {
          puts("Allocation failed storing report.");
          free(report);
          continue;
        }
        memcpy(reports[report_count].data.ptr, report, (size_t)reports[report_count].size + 1);
        free(report);
      }

      report_count++;
    }
    else if (strcmp(buffer, "2") == 0)
    {
      puts("Viewing reports...");
      for (int i = 0; i < report_count; i++)
      {
        printf("Report %d: \n", i + 1);
        if (reports[i].opt == 0)
        {
          printf("%s\n", reports[i].data.ptr ? reports[i].data.ptr : "");
        }
        else
        {
          printf("%s\n", reports[i].data.buf);
        }
        printf("\n");
      }
    }
    else if (strcmp(buffer, "3") == 0)
    {
      puts("Goodbye!");
      break;
    }
    else
    {
      puts("Invalid command.");
    }
  }

  for (int i = 0; i < report_count; i++)
  {
    if (reports[i].opt == 0 && reports[i].data.ptr)
    {
      free(reports[i].data.ptr);
      reports[i].data.ptr = NULL;
    }
  }
  free(reports);
  reports = NULL;

  return 0;
}
