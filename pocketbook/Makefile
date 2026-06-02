CC = $(HOME)/pocketbook-sdk/SDK_481/bin/arm-obreey-linux-gnueabi-gcc
PBSDK = $(HOME)/pocketbook-sdk/SDK_481/arm-obreey-linux-gnueabi/sysroot
CFLAGS = -Wall -std=c99 -D_SVID_SOURCE -D_GNU_SOURCE -I$(PBSDK)/usr/local/include
LDFLAGS = -L$(PBSDK)/usr/local/lib -L$(PBSDK)/usr/lib -linkview -lcurl

SRC = src/main.c src/marsch.c src/sync.c
TARGET = marschnoten.app

all:
	$(CC) $(CFLAGS) $(SRC) -o $(TARGET) $(LDFLAGS)

clean:
	rm -f $(TARGET)
