/* hnconv.c -- host name to host number, from /usr/net/hnames
 *
 * The NOSC install lines compile sndmsg, snd and mailer with
 * /usr/net/hnconv.c, which is not on the tape (as with hnumcvt.c).
 * Reconstructed: /usr/net/hnames is one host per line, "NAME number";
 * hnconv("HARVARD") returns the decimal number string (atoi()d by the
 * caller).  A numeric argument is its own number; unknown names give "0".
 */
char *
hnconv(h)
char *h;
{
	static char num[8];
	char buf[512], name[32];
	int f, n, i, v;
	char *p, *q, *s;

	num[0] = '0'; num[1] = 0;
	s = h;
	while (*s >= '0' && *s <= '9')
		s++;
	if (s != h && *s == 0)
		return (h);
	f = open("/usr/net/hnames", 0);
	if (f < 0)
		return (num);
	n = 0;
	while (n < 500) {
		i = read(f, buf + n, 1);
		if (i != 1)
			break;
		n++;
	}
	close(f);
	buf[n] = 0;
	p = buf;
	while (*p) {
		while (*p == ' ' || *p == '\t' || *p == '\n' || *p == '\r')
			p++;
		if (*p == 0)
			break;
		q = name;
		while (*p > ' ' && q < name + 30)
			*q++ = *p++;
		*q = 0;
		while (*p == ' ')
			p++;
		v = 0;
		while (*p >= '0' && *p <= '9')
			v = v * 10 + *p++ - '0';
		while (*p && *p != '\n')
			p++;
		while (*p == '\n')
			p++;
		s = h;
		q = name;
		while (*q == *s && *q)
			{q++; s++;}
		if (*q == 0 && *s == 0) {
			q = num + 7;
			*q = 0;
			i = v;
			do {
				*--q = '0' + i % 10;
				i = i / 10;
			} while (i > 0);
			return (q);
		}
	}
	return (num);
}
