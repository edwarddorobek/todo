# Todo
*Todo* is my take on a task tracking CLI app. It is designed to be small and fast. It is  intended to be used by one person to manage all their personal tasks. I made this because I needed something to help me keep track of various tasks and their priorities across multiple projects and computers. Most todo apps are way too complex from the user perspective and don't have extensible workflows. *Todo* is the opposite.

The foundation of the CLI is a plain todo.txt that contains all your todo items. If you place it in a network-mapped location, it can be used across multiple computers. Because it is a plain text file, you can easily edit it or use existing text processing tools like `grep`. You can see some example workflows I have setup below.

## Usage

By default, **todo** will search for a todo.txt file in your home directory unless you have specified a `TODO_DIRECTORY` environment variables. I suggest having a primary todo file that is in a directory you can share across multiple computers. Individual complex projects can have their own todo.txt if warranted. In that case, you just make sure your projects working environment sets `TODO_DIRECTORY` on launch. (If you don't use individual environments for large projects, I highly suggest you do!)

### Add

```
todo add "<input text> !<priority level> @<project name>"
```

Add a new todo item to the todo.txt file. By default, the task is added to the top of the file

`!priority level` The numerical priority level of this item. Delimited by space. 0 is th highest priority and higher numbers are lower priority.

`@<project name>` The name of the project associated with this task.

### Log

```
todo log [-n #] [-sort <date|status|priority>] [--reverse_sort] [--simple] [-filter <filter>]
```

Log all items in the todo.txt file. By default, it logs all incomplete items in the order they are encountered in the file.

`-n #` Only log the first # items in the specified sorting order

`[--sort date|project|priority]` Change the sorting order of the log.

|    `date` show the most recent items based on filing date

|    `status` show all open tasks, then all in-progress tasks, then all completed tasks

|    `priority` show all tasks in the priority

`[--reverse_sort]` 

`[--simple]` Only show the completion status and name of the task

### Sort

```
todo sort [-sort <date|project|priority>] [-file <filename>]
```

Sort the todo filed based on specified sorting key. The default option is the file date.

`[--sort date|project|priority]` Change the sorting order of the log.

|    `date` show the most recent items based on filing date

|    `status` show all open tasks, then all in-progress tasks, then all completed tasks

|    `priority` show all tasks in the priority

`[-file <filename>]` Override a specific file that you want sorted.

### Validate

```
todo validate
```

Parse your todo file and report any unexpected formatting.

It is on you to fix the errors since any automated process could have destructive side effects.

### Clean

```
todo clean [-filter <filter>] [--delete] [-inFile <file name>] [-outFile <file name>]
```

Remove all applicable todo items and move them into `todo_archive.txt`. By default, it will remove all completed tasks.

`[-filter <filter>]` A filter that specifies what tasks should be removed

|   `project=<project name>`

|   `date=<file date>` Remove all tasks

`[--delete]` Remove all applicable tasks and send them to the void. Be careful with this! There is no way to recover these items.

`[-inFile <file name>]` Override the file that will be cleaned.

`[-outFile <file name>]` Override the file that will contain the cleaned tasks.

#### Notes
- The inFile and outFile overrides can be utilized to move tasks between various files for project management or fixing mistakes.
- You should follow this command with a sort when it makes sense. For example, I use `todo_archtive.txt` as a journal for my completed tasks so I usually sort it by date completed.

## Workflows

Because **Todo** is a CLI app, you can easily use it to construct workflows that make sense for your work and project management style.

- Easily search your todo list using `grep` or `sed`.
- Every Monday morning, an automated job sends me an email report that describes all incomplete tasks.
- I automatically generate todo items by analyzing comments I have added in my code.
- Registered users, such as managers, can email me to ask what things I am currently working on, and an automated process will use my todo.txt to keep them informed and they can help me prioritize.

You may be inclined to use an LLM additional processing on these workflows; however, I suggest you consider the [social price](https://www.ie.edu/insights/articles/the-social-price-of-ai-communication/) of doing so in your workplace. You likely owe your coworkers some face time! It would be the respectful thing to do.

## todo.txt Format

Below is an example task in your todo.txt. Every todo item starts with a `[` character at the start of a line. All text after the `]` is a 64-bit identifier hash in parentheses followed by the name of the todo item.

- `[]` means the item is open
- `[~]` means the item is in progress
- `[x]` means the item has been completed.

The following lines contain metadata about the task: project, priority, date filed, and date completed.

Then there is a blank line. Everything after this is free-text for descriptions or logging of the task. This continues until a new line with a `[` is encountered.


```
[] (39abef8s) Pending Todo Item 
Project: None
Priority: 0
Date Filed: 5 June 2025
Date Completed:

George asked me to fix this bug with version 3.4. Here are the repro steps:

1) run the app
2) press the circle button

[x] Complete Todo Item (30b8dfa)
Project: None
Priority: 2
Date Filed: 2 June 2025
Date Completed: 3 June 2025

Alex asked me to implement a logging feature for our app.

```