FROM python:3.12-slim

# Create web user
RUN adduser --disabled-password --no-create-home web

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
USER web

# Expose challenge port
EXPOSE 8011

# Run application
ENTRYPOINT [ "gunicorn", "--worker-class", "gevent", "--bind", "0.0.0.0:8011", "run:app" ]
