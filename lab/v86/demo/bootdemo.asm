; Bootdisk v86-pilot: liten bootbar x86-demonstrasjon.
; Teknisk demonstrasjon - ikke et program fra K-CD.
;
; Tekstskjermen bruker VGA-tegnsett CP437: det har aa (0x86) og ae (0x91), men ikke oe.
; Tekstene er derfor skrevet uten oe.
;
; Egenutviklet for Bootdisk (2026). Ingen fremmed kode, ingen BIOS- eller OS-filer.
; Bygg: nasm -f bin -o bootdemo.img bootdemo.asm   (se lab/v86/demo/README.md)
;
; Sektor 0 er en vanlig MBR-oppstartssektor som leser resten av programmet fra samme
; disk (int 13h) til 0000:7E00 og hopper dit. Programmet bruker bare BIOS-tjenester og
; tekstskjermen (B800:0000, 80x25). Det venter med HLT mellom avbrudd, så en ledig
; maskin bruker lite CPU i emulatoren.

BITS 16
ORG 0x7C00

STAGE2_SECTORS equ 4
COUNTER_SECTOR equ 7                    ; CHS-sektor 7 = LBA 6, etter programmet
COUNTER_MAGIC  equ 0xB0D1

start:
        cli
        xor ax, ax
        mov ds, ax
        mov es, ax
        mov ss, ax
        mov sp, 0x7C00
        sti
        mov [boot_drive], dl

        mov ah, 0x02                    ; les sektorer (CHS)
        mov al, STAGE2_SECTORS
        mov ch, 0
        mov cl, 2                       ; sektor 2 (1-basert)
        mov dh, 0
        mov dl, [boot_drive]
        mov bx, stage2
        int 0x13
        jc disk_error
        cmp al, STAGE2_SECTORS
        jne disk_error
        jmp stage2

disk_error:
        mov si, msg_disk_error
.next:  lodsb
        test al, al
        jz .halt
        mov ah, 0x0E
        mov bx, 0x0007
        int 0x10
        jmp .next
.halt:  hlt
        jmp .halt

msg_disk_error: db "BOOTDISK DEMO: kunne ikke lese disken.", 0
boot_drive:     db 0

        times 510 - ($ - $$) db 0
        dw 0xAA55

; ---------------------------------------------------------------------------
; Del 2 (sektor 2 og videre)
; ---------------------------------------------------------------------------

ATTR_BG     equ 0x1F   ; hvit paa blaa
ATTR_TITLE  equ 0x70   ; svart paa lysegraa
ATTR_LABEL  equ 0x1B   ; lys cyan paa blaa
ATTR_VALUE  equ 0x1E   ; gul paa blaa
ATTR_INPUT  equ 0x0F   ; hvit paa svart
LINE_MAX    equ 60

stage2:
        mov ax, 0x0003                  ; 80x25 tekstmodus, toemmer skjermen
        int 0x10
        mov ah, 0x01                    ; skjul markoeren fra BIOS
        mov cx, 0x2000
        int 0x10

        mov ax, 0xB800
        mov es, ax

        ; hele skjermen blaa
        xor di, di
        mov ax, (ATTR_BG << 8) | ' '
        mov cx, 80 * 25
        rep stosw

        ; tittellinje
        mov di, 0
        mov ax, (ATTR_TITLE << 8) | ' '
        mov cx, 80
        rep stosw
        mov si, txt_title
        mov di, (0 * 80 + 2) * 2
        mov ah, ATTR_TITLE
        call puts

        mov si, txt_l2
        mov di, (2 * 80 + 2) * 2
        mov ah, ATTR_BG
        call puts
        mov si, txt_l3
        mov di, (3 * 80 + 2) * 2
        mov ah, ATTR_BG
        call puts
        mov si, txt_l4
        mov di, (4 * 80 + 2) * 2
        mov ah, ATTR_BG
        call puts

        mov si, txt_lbl_time
        mov di, (7 * 80 + 2) * 2
        mov ah, ATTR_LABEL
        call puts
        mov si, txt_lbl_count
        mov di, (8 * 80 + 2) * 2
        mov ah, ATTR_LABEL
        call puts
        mov si, txt_lbl_last
        mov di, (9 * 80 + 2) * 2
        mov ah, ATTR_LABEL
        call puts
        mov si, txt_lbl_line
        mov di, (11 * 80 + 2) * 2
        mov ah, ATTR_LABEL
        call puts

        mov si, txt_help1
        mov di, (15 * 80 + 2) * 2
        mov ah, ATTR_BG
        call puts
        mov si, txt_help2
        mov di, (16 * 80 + 2) * 2
        mov ah, ATTR_BG
        call puts

        mov si, txt_footer
        mov di, (23 * 80 + 2) * 2
        mov ah, ATTR_LABEL
        call puts

        ; tom inndatalinje (svart felt)
        mov di, (12 * 80 + 2) * 2
        mov ax, (ATTR_INPUT << 8) | ' '
        mov cx, LINE_MAX + 2
        rep stosw

        ; Oppstartsteller i sektor 7 paa disken: les, oek, skriv tilbake. En varm omstart
        ; av samme disk viser 2, 3, ...; en helt ny oekt fra uendret grunnimage viser 1.
        call boot_counter

        ; starttid fra BIOS-klokken (int 1Ah: tikk siden midnatt i CX:DX)
        xor ah, ah
        int 0x1A
        mov [start_ticks], dx
        mov [start_ticks + 2], cx

        call draw_last
        call draw_count
        call draw_line

main_loop:
        call draw_time
        mov ah, 0x01                    ; er det en tast i bufferet?
        int 0x16
        jz .idle
        xor ah, ah                      ; hent tasten: AH = skannekode, AL = tegn
        int 0x16
        call handle_key
        jmp main_loop
.idle:
        sti
        hlt                             ; vent paa neste avbrudd (timer/tastatur)
        jmp main_loop

; AH = skannekode, AL = ASCII
handle_key:
        mov [last_scan], ah
        mov [last_char], al
        inc word [key_count]
        cmp al, 0x08                    ; Backspace
        je .backspace
        cmp al, 0x0D                    ; Enter: toem linjen
        je .clear
        cmp al, 0x20
        jb .done
        cmp al, 0x7E
        ja .done
        mov bx, [line_len]
        cmp bx, LINE_MAX
        jae .done
        mov [line_buf + bx], al
        inc word [line_len]
        jmp .done
.backspace:
        cmp word [line_len], 0
        je .done
        dec word [line_len]
        jmp .done
.clear:
        mov word [line_len], 0
.done:
        call draw_last
        call draw_count
        call draw_line
        ret

draw_time:
        xor ah, ah
        int 0x1A
        sub dx, [start_ticks]
        sbb cx, [start_ticks + 2]
        cmp cx, 0x10                    ; midnattsskifte eller svaert lang kjoering:
        jb .ok                          ; begynn tellingen paa nytt i stedet for
        xor ah, ah                      ; aa dele med for stort tall (#DE)
        int 0x1A
        mov [start_ticks], dx
        mov [start_ticks + 2], cx
        xor dx, dx
        xor cx, cx
.ok:
        ; tikk -> sekunder: 18,2 tikk per sekund, regn (tikk * 10) / 182
        mov ax, dx
        mov dx, cx
        mov bx, 10
        ; 32-bit * 10 (DX:AX) - holder for de foerste ~6 timene
        push dx
        mul bx                          ; DX:AX = AX*10
        mov si, ax
        mov cx, dx
        pop ax
        mul bx
        add cx, ax
        mov dx, cx
        mov ax, si
        mov bx, 182
        div bx                          ; AX = sekunder (kutter ved 65535)
        mov di, (7 * 80 + 20) * 2
        mov bl, ATTR_VALUE
        call put_dec5
        mov si, txt_seconds
        mov di, (7 * 80 + 26) * 2
        mov ah, ATTR_VALUE
        call puts
        ret

draw_count:
        mov ax, [key_count]
        mov di, (8 * 80 + 20) * 2
        mov bl, ATTR_VALUE
        call put_dec5
        ret

draw_last:
        mov di, (9 * 80 + 20) * 2
        mov ax, (ATTR_VALUE << 8) | ' '
        mov cx, 40
        rep stosw
        cmp word [key_count], 0
        jne .have
        mov si, txt_none
        mov di, (9 * 80 + 20) * 2
        mov ah, ATTR_VALUE
        call puts
        ret
.have:
        mov di, (9 * 80 + 20) * 2
        mov al, [last_char]
        cmp al, 0x20
        jb .special
        cmp al, 0x7E
        ja .special
        mov si, txt_char
        mov ah, ATTR_VALUE
        call puts                       ; DI peker etter teksten
        mov al, [last_char]
        mov ah, ATTR_VALUE
        mov byte [es:di], "'"
        mov [es:di + 1], ah
        mov [es:di + 2], al
        mov [es:di + 3], ah
        mov byte [es:di + 4], "'"
        mov [es:di + 5], ah
        add di, 6
        jmp .scan
.special:
        mov si, txt_special
        mov ah, ATTR_VALUE
        call puts
.scan:
        mov si, txt_scan
        mov ah, ATTR_VALUE
        call puts
        mov al, [last_scan]
        mov ah, ATTR_VALUE
        call put_hex8
        ret

draw_line:
        mov di, (12 * 80 + 3) * 2
        xor bx, bx
.loop:
        cmp bx, LINE_MAX
        jae .cursor
        mov al, ' '
        cmp bx, [line_len]
        jae .put
        mov al, [line_buf + bx]
.put:
        mov ah, ATTR_INPUT
        stosw
        inc bx
        jmp .loop
.cursor:
        ; synlig markoer etter siste tegn
        mov bx, [line_len]
        shl bx, 1
        mov di, (12 * 80 + 3) * 2
        add di, bx
        mov ax, (0x70 << 8) | ' '
        cmp word [line_len], LINE_MAX
        jae .end
        stosw
.end:
        ret

boot_counter:
        push es
        xor ax, ax
        mov es, ax
        mov ax, 0x0201                  ; les 1 sektor
        mov cx, COUNTER_SECTOR
        xor dh, dh
        mov dl, [boot_drive]
        mov bx, sector_buf
        int 0x13
        jc .fail
        cmp word [sector_buf], COUNTER_MAGIC
        je .known
        mov word [sector_buf], COUNTER_MAGIC
        mov word [sector_buf + 2], 0
.known:
        inc word [sector_buf + 2]
        mov ax, 0x0301                  ; skriv 1 sektor
        mov cx, COUNTER_SECTOR
        xor dh, dh
        mov dl, [boot_drive]
        mov bx, sector_buf
        int 0x13
        jc .fail
        pop es
        mov si, txt_lbl_boots
        mov di, (10 * 80 + 2) * 2
        mov ah, ATTR_LABEL
        call puts
        mov ax, [sector_buf + 2]
        mov di, (10 * 80 + 20) * 2
        mov bl, ATTR_VALUE
        call put_dec5
        mov si, txt_boots_note
        mov di, (10 * 80 + 26) * 2
        mov ah, ATTR_LABEL
        call puts
        ret
.fail:
        pop es
        mov si, txt_disk_rw
        mov di, (10 * 80 + 2) * 2
        mov ah, ATTR_VALUE
        call puts
        ret

; DS:SI = nullterminert tekst, ES:DI = skjermposisjon, AH = attributt
puts:
        lodsb
        test al, al
        jz .end
        stosw
        jmp puts
.end:
        ret

; AX = tall, ES:DI = posisjon, BL = attributt. Skriver fem sifre med ledende nuller.
put_dec5:
        add di, 8
        mov cx, 5
        mov si, 10
.digit:
        xor dx, dx
        div si
        add dl, '0'
        mov [es:di], dl
        mov [es:di + 1], bl
        sub di, 2
        loop .digit
        add di, 12
        ret

; AL = byte, AH = attributt
put_hex8:
        push ax
        shr al, 4
        call .nib
        pop ax
        and al, 0x0F
.nib:
        and al, 0x0F
        add al, '0'
        cmp al, '9'
        jbe .out
        add al, 7
.out:
        stosw
        ret

txt_title:      db "BOOTDISK  ", 0xB3, "  Teknisk demonstrasjon - ikke et program fra K-CD", 0
txt_l2:         db "Denne lille x86-maskinen g", 0x86, "r i nettleseren din med v86.", 0
txt_l3:         db "Programmet er laget for Bootdisk-piloten og startet fra en egen liten disk.", 0
txt_l4:         db "Den beviser motor og integrasjon, ikke at K-CD-programmer virker.", 0
txt_lbl_time:   db "Tid siden start:", 0
txt_lbl_count:  db "Tastetrykk:", 0
txt_lbl_last:   db "Siste tast:", 0
txt_lbl_line:   db "Skriv noe (Enter sletter linjen, Backspace ett tegn):", 0
txt_help1:      db "Tastene g", 0x86, "r bare til maskinen mens spilleren har fokus.", 0
txt_help2:      db "Esc i nettleseren slipper tastaturet. Ingen nettverk, ingen lagring.", 0
txt_footer:     db "bootdisk.no ", 0xFA, " v86-pilot ", 0xFA, " egenutviklet bootdemo, versjon 1", 0
txt_lbl_boots:  db "Oppstart nr.:", 0
txt_boots_note: db " p", 0x86, " denne disken (ny ved Start p", 0x86, " nytt)", 0
txt_disk_rw:    db "Kunne ikke lese/skrive oppstartstelleren.", 0
txt_seconds:    db " s", 0
txt_none:       db "(ingen enn", 0x86, ")", 0
txt_char:       db "tegn ", 0
txt_special:    db "(spesialtast)", 0
txt_scan:       db "  skannekode ", 0

start_ticks:    dd 0
key_count:      dw 0
line_len:       dw 0
last_scan:      db 0
last_char:      db 0
line_buf:       times LINE_MAX db 0
sector_buf      equ 0x9000              ; arbeidsbuffer for sektor 7 (utenfor programmet)

        times (512 * (STAGE2_SECTORS + 1)) - ($ - $$) db 0
; Sektor 7 (LBA 6): oppstartstelleren starter tom i grunnimaget.
        times (512 * (COUNTER_SECTOR - 1)) - ($ - $$) db 0
        times 512 db 0
; Disken fylles ut til 32 KiB slik at den ser ut som en liten harddisk.
        times 32768 - ($ - $$) db 0
