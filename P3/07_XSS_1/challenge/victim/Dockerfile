FROM python:3.12-slim

# Create victim user
RUN adduser --disabled-password victim

# Set up application
RUN mkdir /app
WORKDIR /app

# Copy requirements
COPY ./requirements.txt /app

# Install Python modules
RUN pip install --upgrade pip
RUN pip install -r requirements.txt

# Copy application
COPY . /app

# Switch to unprivileged user
USER victim

# Run application
ENTRYPOINT [ "python3", "victim.py" ]
