# Serial Protocol

Line based ASCII protocol.




## Note On
***********************
N <motor> <note> <duration_ms>
***********************

Example:
***********************
N 0 60 300
***********************




## Note Off
***********************
F <motor>
***********************

Example:
***********************
F 0
***********************




## Panic
***********************
P
***********************
Stops all motors.




## Reverse Limit
***********************
R <motor> <limit>
***********************

Example:
***********************
R 0 400
***********************




The motor moves from 0 to limit, then back to 0, repeatedly.
