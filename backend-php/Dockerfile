# Stage 1: production Composer dependencies only (no PHPUnit/PHPStan)
FROM composer:2 AS vendor
WORKDIR /app
COPY composer.json composer.lock ./
RUN composer install --no-dev --no-interaction --prefer-dist --optimize-autoloader --no-scripts

# Stage 2: Apache + PHP runtime
FROM php:8.3-apache
ENV APACHE_DOCUMENT_ROOT=/var/www/html/public
RUN a2enmod rewrite headers \
 && sed -ri "s#/var/www/html#${APACHE_DOCUMENT_ROOT}#g" /etc/apache2/sites-available/*.conf /etc/apache2/apache2.conf /etc/apache2/conf-available/*.conf \
 && sed -ri 's#AllowOverride None#AllowOverride All#' /etc/apache2/apache2.conf
WORKDIR /var/www/html
COPY --from=vendor /app/vendor ./vendor
COPY src ./src
COPY public ./public
COPY resources ./resources
RUN mkdir -p storage && chown -R www-data:www-data storage
# Runtime configuration comes from environment variables (see ../.env.example)
ENV DB_PATH=/var/www/html/storage/app.sqlite
EXPOSE 80
HEALTHCHECK --interval=10s --timeout=5s --retries=6 CMD php -r 'exit(@file_get_contents("http://127.0.0.1/api/health") ? 0 : 1);'
