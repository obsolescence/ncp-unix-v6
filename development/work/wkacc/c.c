#
/*
 *	unix configuration table
 */
#define ED  6
#define VER 2
#define MAJ 2
#define MIN 3

int unixid  {( (ED<<12) | (VER<<8)|(MAJ<<4)|MIN)};
char id[] "~|^`Green-40 network UNIX Vx.x DN root=/dev/rl0 swap=/dev/rl0\n";

extern nodev(), nulldev();

int	(*bdevsw[])()
{
	&nodev,         &nodev,         &nodev,         0,      /*0- rk */
	&nulldev,	&nulldev,	&rlstrategy,	&rltab,	/*1- rl */
	0
};
int nblkdev 2;

int	(*cdevsw[])()
{
	&klopen,   &klclose,  &klread,   &klwrite,  &klsgtty,   /*0- console */
	&nulldev,  &nulldev,  &rlread,   &rlwrite,  &nodev,	/*1- rl */
	&dhopen,   &dhclose,  &dhread,   &dhwrite,  &dhsgtty,   /*2- dh */
	&nulldev,  &nulldev,  &mmread,   &mmwrite,  &nodev,     /*3- mem */
	&syopen,   &nulldev,  &syread,   &sywrite,  &sysgtty,   /*4- tty */
	&ncpopen,  &ncpclose, &ncpread,  &ncpwrite, &nodev,     /*5- net */
	&ptcopen,  &ptcclose, &ptcread,  &ptcwrite, &ptysgtty,  /*6- pty controller */
	&ptsopen,  &ptsclose, &ptsread,  &ptswrite, &ptysgtty,  /*7- pty slave */
	0
};
int nchrdev 8;

int     rootdev {(1<<8)|0};     /* /dev/rl0  */
int     swapdev {(1<<8)|0};     /* /dev/rl0  */
int     swplo   19000;
int     nswap   1240;
