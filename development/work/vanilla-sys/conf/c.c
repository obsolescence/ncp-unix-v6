/*
 */

int	(*bdevsw[])()
{
	&nodev,		&nodev,		&nodev,		0,	/* rk */
	&nodev,		&nodev,		&nodev,		0,	/* rp */
	&nodev,		&nodev,		&nodev,		0,	/* rf */
	&tmopen,	&tmclose,	&tmstrategy, 	&tmtab,	/* tm */
	&nulldev,	&tcclose,	&tcstrategy, 	&tctab,	/* tc */
	&nodev,		&nodev,		&nodev,		0,	/* hs */
	&nodev,		&nodev,		&nodev,		0,	/* hp */
	&nodev,		&nodev,		&nodev,		0,	/* ht */
	&nulldev,	&nulldev,	&rlstrategy, 	&rltab,	/* rl */
	0
};

int	(*cdevsw[])()
{
	&klopen,   &klclose,  &klread,   &klwrite,  &klsgtty,	/* console */
	&nodev,    &nodev,    &nodev,    &nodev,    &nodev,	/* pc */
	&nodev,    &nodev,    &nodev,    &nodev,    &nodev,	/* lp */
	&nodev,    &nodev,    &nodev,    &nodev,    &nodev,	/* dc */
	&nodev,    &nodev,    &nodev,    &nodev,    &nodev,	/* dh */
	&nodev,    &nodev,    &nodev,    &nodev,    &nodev,	/* dp */
	&nodev,    &nodev,    &nodev,    &nodev,    &nodev,	/* dj */
	&nodev,    &nodev,    &nodev,    &nodev,    &nodev,	/* dn */
	&nulldev,  &nulldev,  &mmread,   &mmwrite,  &nodev,	/* mem */
	&nodev,    &nodev,    &nodev,    &nodev,    &nodev,	/* rk */
	&nodev,    &nodev,    &nodev,    &nodev,    &nodev,	/* rf */
	&nodev,    &nodev,    &nodev,    &nodev,    &nodev,	/* rp */
	&tmopen,   &tmclose,  &tmread,   &tmwrite,  &nodev,	/* tm */
	&nodev,    &nodev,    &nodev,    &nodev,    &nodev,	/* hs */
	&nodev,    &nodev,    &nodev,    &nodev,    &nodev,	/* hp */
	&nodev,    &nodev,    &nodev,    &nodev,    &nodev,	/* ht */
	&nulldev,   &nulldev,  &rlread,   &rlwrite,  &nodev,	/* rl */
	0
};

int	rootdev	{(8<<8)|0};
int	swapdev	{(8<<8)|0};
int	swplo	19000;	/* cannot be zero */
int	nswap	1240;
