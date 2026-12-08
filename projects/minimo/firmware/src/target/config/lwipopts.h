/* lwIP-Einstellungen: nur IPv4/UDP über SLIP, Sockets-API für xbot */
#ifndef LWIPOPTS_H
#define LWIPOPTS_H

#define NO_SYS                      0
#define SYS_LIGHTWEIGHT_PROT        1
#define LWIP_TCPIP_CORE_LOCKING     1

#define LWIP_IPV4                   1
#define LWIP_IPV6                   0
#define LWIP_ARP                    0
#define LWIP_ETHERNET               0
#define LWIP_ICMP                   1   /* ping vom Pi zur Fehlersuche */
#define LWIP_IGMP                   0
#define LWIP_DHCP                   0
#define LWIP_AUTOIP                 0
#define LWIP_DNS                    0
#define LWIP_UDP                    1
#define LWIP_TCP                    0
#define LWIP_RAW                    0

#define LWIP_NETCONN                1
#define LWIP_SOCKET                 1
#define LWIP_COMPAT_SOCKETS         0
#define LWIP_POSIX_SOCKETS_IO_NAMES 0
#define LWIP_SO_RCVTIMEO            1
#define SO_REUSE                    1
#define LWIP_TIMEVAL_PRIVATE        0
#define LWIP_ERRNO_STDINCLUDE       1
#define LWIP_SOCKET_SELECT          0
#define LWIP_SOCKET_POLL            0

#define LWIP_HAVE_SLIPIF            1
#define SLIP_USE_RX_THREAD          1
#define SLIP_RX_FROM_ISR            0
#define SLIPIF_THREAD_NAME          "slip"
#define SLIPIF_THREAD_STACKSIZE     512
#define SLIPIF_THREAD_PRIO          4

#define TCPIP_THREAD_NAME           "tcpip"
#define TCPIP_THREAD_STACKSIZE      1024
#define TCPIP_THREAD_PRIO           4
#define TCPIP_MBOX_SIZE             8
#define DEFAULT_UDP_RECVMBOX_SIZE   6
#define DEFAULT_THREAD_STACKSIZE    512
#define LWIP_FREERTOS_THREAD_STACKSIZE_IS_STACKWORDS 0

/* Speicher */
#define MEM_ALIGNMENT               4
#define MEM_SIZE                    (6 * 1024)
#define MEMP_NUM_PBUF               8
#define MEMP_NUM_UDP_PCB            4
#define MEMP_NUM_NETCONN            4
#define MEMP_NUM_NETBUF             6
#define MEMP_NUM_TCPIP_MSG_INPKT    8
#define PBUF_POOL_SIZE              6
#define PBUF_POOL_BUFSIZE           1536

#define LWIP_NETIF_LINK_CALLBACK    0
#define LWIP_NETIF_STATUS_CALLBACK  0
#define LWIP_STATS                  0
#define LWIP_DEBUG                  0
#define CHECKSUM_CHECK_UDP          1

#endif
