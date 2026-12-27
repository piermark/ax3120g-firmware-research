/* Il modulo è ricompilato da prefs.S. Gli avvii di appmainprog usano i due ELF del kit invariati. */
#define _GNU_SOURCE
#include <stdint.h>
#include <stdlib.h>
#include <stdio.h>
#include <string.h>
#include <sys/inotify.h>
#include <errno.h>
#include <unistd.h>
#include <poll.h>
typedef unsigned char byte;
extern void lab_save(byte *),lab_restore(byte *);
#ifndef DIR
#define DIR "/data/misc"
#endif
#define RECORD "ax3120_dts.v1"
#define CHECK(x) do { if(!(x)){fprintf(stderr,"TEST_FAIL line=%d errno=%d\n",__LINE__,errno);return 1;} } while(0)
static int observe(void) {
    int fd=inotify_init1(IN_CLOEXEC);
    CHECK(fd>=0);
    int wd=inotify_add_watch(fd,DIR,IN_OPEN|IN_ACCESS|IN_CREATE|IN_DELETE|IN_MOVED_TO|IN_MOVED_FROM|IN_MODIFY|IN_DELETE_SELF|IN_MOVE_SELF);
    CHECK(wd>=0);
    puts("READY");
    unsigned seen=0;
    struct pollfd p={.fd=fd,.events=POLLIN};
    for(;;){
        int result=poll(&p,1,35000);
        if(result<0 && errno==EINTR)continue;
        CHECK(result>0 && (p.revents&POLLIN));
        _Alignas(struct inotify_event) byte buf[8192];
        ssize_t size=read(fd,buf,sizeof buf);CHECK(size>0);
        for(ssize_t n=0;n<size;){
            struct inotify_event *e=(void*)(buf+n);
            n+=sizeof(*e)+e->len;
            CHECK(n<=size);
            if(e->mask&(IN_IGNORED|IN_Q_OVERFLOW|IN_DELETE_SELF|IN_MOVE_SELF)){puts("EVENTS_LOST");return 3;}
            if(!e->len) continue;
            int field=(!strcmp(e->name,RECORD))?0:(!strcmp(e->name,"app.cfg")?1:2);
            if(field==2)continue;
            unsigned flags[3]={IN_OPEN, IN_ACCESS, IN_MODIFY|IN_CREATE|IN_DELETE|IN_MOVED_FROM|IN_MOVED_TO};
            const char *labels[3]={"OPEN","ACCESS","CHANGE"};
            for(int i=0;i<3;i++){
                unsigned bit=1u<<(field*3+i);
                if((e->mask&flags[i]) && !(seen&bit)){
                    printf("%s_%s\n",field?"CFG":"PREF",labels[i]);
                    seen|=bit;
                }
            }
        }
    }
}
static void expected(byte *s,int b){
    memset(s,0xa5,60);s[27]=b;s[56]=1-b;
    uint32_t dcl=b?5:3, drc=b?1:2;
    memcpy(s+52,&dcl,4);memcpy(s+48,&drc,4);
}
#include <sys/stat.h>
#include <fcntl.h>
/* Nel solo contenitore MAS. Nessuna connessione né invio al socket.
 * Si riproduce la notifica a file di ipcd solo se il servizio vero è in ascolto. */
static int ready(int publish) {
    const char *sock="/tmp/mas_ipc_app_server";
    const char *flag="/tmp/mas_ipc_app_ready";
    struct stat s;
    if(lstat(sock,&s)<0 || !S_ISSOCK(s.st_mode) || s.st_uid!=getuid()){
        puts("SOCKET_ASSENTE");return 11;
    }
    FILE *fp=fopen("/proc/net/unix","r");
    if(!fp){puts("VERIFICA_SOCKET_NON_DISPONIBILE");return 12;}
    char line[512];
    int found=0;
    while(fgets(line,sizeof line,fp)){
        char *save=NULL;
        char *t=strtok_r(line," \t\n",&save);
        int k=0, flags=0, type=0, state=0;
        while(t){
            if(k==3)flags=strtol(t,NULL,16);
            if(k==4)type=strtol(t,NULL,16);
            if(k==5)state=strtol(t,NULL,16);
            if(k==7 && !strcmp(t,sock) && (flags&0x10000) && type==1 && state==1)found++;
            k++;
            t=strtok_r(NULL," \t\n",&save);
        }
    }
    fclose(fp);
    if(found!=1){puts("SOCKET_NON_IN_ASCOLTO");return 13;}
    if(!publish){puts("SOCKET_IN_ASCOLTO");return 0;}
    if(lstat(flag,&s)==0){
        if(!S_ISREG(s.st_mode) || s.st_uid!=getuid()){puts("STATO_INATTESO");return 14;}
        puts("SOCKET_IN_ASCOLTO FILE_PRESENTE");return 0;
    }
    int fd=open(flag,O_CREAT|O_EXCL|O_NOFOLLOW|O_WRONLY|O_CLOEXEC,0600);
    if(fd<0 || close(fd)){puts("ERRORE_NOTIFICA");return 15;}
    puts("SOCKET_IN_ASCOLTO NOTIFICA_IPCD_SIMULATA");
    return 0;
}

int main(int argc,char **argv){
    setvbuf(stdout,NULL,_IONBF,0);
    CHECK(getuid()!=0 && getenv("AX_TEST") && !strcmp(getenv("AX_TEST"),"1"));
    CHECK(argc>=2);
    if(!strcmp(argv[1],"publish"))return ready(1);
    if(!strcmp(argv[1],"check"))return ready(0);
    if(!strcmp(argv[1],"observe"))return observe();
    CHECK(argc==3 && (!strcmp(argv[2],"A")||!strcmp(argv[2],"B")));
    _Alignas(4) byte ref[60],s[60];
    expected(ref,argv[2][0]=='B');
    if(!strcmp(argv[1],"write")){
        memcpy(s,ref,60);lab_save(s);CHECK(!memcmp(ref,s,60));
        FILE *f=fopen(DIR "/" RECORD,"rb");CHECK(f);
        byte out[14];size_t len=fread(out,1,sizeof out,f);CHECK(len==13 && feof(f) && !ferror(f));
        CHECK(!fclose(f)); CHECK(!memcmp(out,"DTSP\1",5) && out[5]==ref[27] && out[6]==ref[56] && out[7]==ref[52] && out[8]==ref[48]);
        puts("WRITE_OK");return 0;
    }
    CHECK(!strcmp(argv[1],"read"));
    memset(s,0xa5,60);lab_restore(s);CHECK(!memcmp(ref,s,60));
    puts("READ_OK");return 0;
}
