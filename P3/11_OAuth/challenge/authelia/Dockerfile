FROM authelia/authelia:4.37.5

# Set timezone
ENV TZ=Austria/Vienna

# Copy configuration
RUN mkdir /config
COPY . /config

# Expose challenge port
EXPOSE 8012
