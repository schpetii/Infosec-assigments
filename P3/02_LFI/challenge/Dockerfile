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

# Prepare files directory
RUN mkdir /app/files
RUN chown -R web:web /app/files

# Copy application
COPY . /app

# Switch to unprivileged user
USER web

# Expose challenge port
EXPOSE 8002

# Run application
ENTRYPOINT [ "gunicorn", "--worker-class", "gevent", "--bind", "0.0.0.0:8002", "run:app" ]
