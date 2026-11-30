CREATE USER 'clinic_user'@'localhost'
IDENTIFIED BY '29';

GRANT SELECT, INSERT, UPDATE
ON clinic_system.*
TO 'clinic_user'@'localhost';

FLUSH PRIVILEGES;