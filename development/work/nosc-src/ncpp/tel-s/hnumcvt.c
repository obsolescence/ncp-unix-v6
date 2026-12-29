#/*
 *	hnumcvt.c -- host number to name, from /usr/net/hnames
 *
 *	/usr/net/hnames: one host per line, "NAME decimal-number".
 *	Reconstructed: the distribution's svrtel/netpr call hnumcnv() but
 *	the file itself was not in the NOSC tape.
 */
char *hnumcnv(h)
int h;
{
	static char name[16];
	char buf[512];
	int f, n, i, v;
	char *p, *q;

	name[0] = 0;
	f = open("/usr/net/hnames", 0);
	if (f >= 0) {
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
			while (*p > ' ' && q < name + 15)
				*q++ = *p++;
			*q = 0;
			while (*p == ' ' || *p == '\t')
				p++;
			v = 0;
			while (*p >= '0' && *p <= '9')
				v = v * 10 + *p++ - '0';
			while (*p && *p != '\n')
				p++;
			while (*p == '\n')
				p++;
			if (v == h)
				return (name);
		}
	}
	q = name + 15;
	*q = 0;
	i = h;
	do {
		*--q = '0' + i % 10;
		i = i / 10;
	} while (i > 0);
	return (q);
}
