ihbget()	/* stands for imp host buffer getter */
{
	register struct netbuf *bp;

	/* called when there is data to buffer from the imp */
	/* appendb returns 0 if cant get buffer */

	if( bp=appendb( impi_msg ) )
	{
		impi_msg = bp;
		impread( bp->b_data, net_b_size);
	}
	else
	{
		printf("\nIMP:Flush(No Bfrs)\n");
		flushimp();
	}
}

/*\fname:
	hh1

function:
	To search through host to host protocol messages strip out any
	that apply to the user ( allocates for now )

algorithm:
	Looks through each buffer of the message on host to host
	protocol boundaries for and allocate protocol msg. When
	one is found, copies the msg into hhmsg and overwrites
	with host to host nops. Calls allocate with the allocate
	protocol command with deals with it at the user level.
	once all the msg has been passed through, it as well as
	the imp to host leader is passed to the ncpdaemon for further
	processing.

parameters:
	none

returns:
	nothing

globals:
	impi_msg
	hhsize[]
	imp.nrcv

calls:
	allocate		to deal with allocate commands rcvd from net
	to_ncp			to send uninteresting protocol to ncpdaemon
	prt_dbg			to note all flush calls if in debug mode
	bytesout
	catmsg
	imphostlink
	vectomsg

called by:
	hh

history:

	initial coding 1/7/75 by Steve Holmgren
	modified 1/1/77 by Steve Holmgren to simplify and correct bug
	related to hh protocal crossing buffer boundary
	Modified 6/26/78 by Greg Noel to remove use of impi_mlen.

\f*/
hh1()
{

	register char *sktp;
	register int hhcom, cnt;
	char *daemsg, hhproto [15];

	daemsg = 0;
	while( impi_msg ) {	/* while things in msg */
#ifndef UCBUFMOD
		hhcom = (impi_msg->b_qlink)->b_data[0] & 0377;
#endif UCBUFMOD
#ifdef UCBUFMOD
		hhcom = fbbyte(impi_msg->b_qlink->b_loc, 0);
#endif UCBUFMOD
		if( hhcom > NUMHHOPS ) {
			daemsg = catmsg( daemsg,impi_msg );
			goto fordaemon;
		}

		cnt = hhsize[ hhcom ];	/* get bytes in this command */

		if( bytesout( &impi_msg,&hhproto,cnt,1) );	/* msg not long enough */
		else
		if( hhcom == hhall && (sktp=imphostlink( hhproto[1]|0200 )) ) {
			allocate( sktp,&hhproto );
			continue;
		}
		else
		if( hhcom == hhins && (sktp=imphostlink( hhproto[1]&0177 )) ) {
			if( (sktp -> r_rdproc) -> p_stat ) {	/* there ? */
				psignal( sktp->r_rdproc,SIGINR );
			}
			continue;
		}
		else
		if( hhcom == hhinr && (sktp=imphostlink( hhproto[1]|0200 )) ) {
			if( (sktp -> r_rdproc) -> p_stat ) {
				psignal (sktp -> w_wrtproc, SIGINR);
			}
			continue;
		}
		else
		if( hhcom == hhnop )
			continue;

		vectomsg( &hhproto,cnt,&daemsg,1 );	/* got here then give it to daemon */
	}

	if( daemsg != 0 )		/* something in msg */
fordaemon:
		to_ncp (&imp.nrcv, 5, daemsg);	/* send to daemon */
}

/*\fname:
	allocate

function:
	To look over host to host allocate protocol messages .
	determine whether they are going to ncpdaemon or user
	send off to ncpdaemon, inc appropriate user fields.

algorithm:
	if host_link in conn tab
		if socket flags say to ncpdaemon
			send to ncpdaemon with imp to host leader
		else
			update num of messages alocated
			update number of bits allocated
			tell user allocate came in
			let user run

parameters:
	allocp 	pointer to a host host allocate

returns:
	nothing

globals:
	imp.nrcv
	sktp->w_msgs=
	sktp->w_falloc=
	sktp->w_flags=

calls:
	imphostlink		to get pointer to socket inode from host link
	vectomsg		to build a msg from vec passed to send to ncp daemon
	to_ncp			to ship the allocate off to the ncp daemon
	dpadd (sys)		to add two double precision words
	wakeup (sys)		to let the user run

called by:
	hh1

history:

	initial coding 1/7/75 by Steve Holmgren
	modified to awake "awaiting" processes 8/14/78 S.Y. Chiu
\f*/

allocate( skt_ptr,allocp )
struct wrtskt *skt_ptr;
{

	/* called from hh1 when a hh allocate is received */
	register char *ap;
	register struct wrtskt *sktp;
	struct netbuf *msgp;

	sktp = skt_ptr;
	ap = allocp;
	msgp = 0;
	if (sktp->w_flags & n_toncp)
	{
		vectomsg( ap,8,&msgp,1 );
		to_ncp( &imp.nrcv,5,msgp );
	}
	else
	{
		sktp->w_msgs =+ swab( ap->a_msgs );
		sktp->w_falloc[0] =+ swab(ap->a_bitshi);
		dpadd(sktp->w_falloc,swab(ap->a_bitslo));
		sktp->w_flags =| n_allocwt;
		wakeup( sktp );
	}
}

/*\fname:
	rmovepad

function:
	To remove the padding attached to every host host protocol msg
	and standard message by the imp

algorithm:
	given a bytesize in number of bytes in that size, calculate
	the number of 8 bit bytes.
	set the message length to that size
	run through the message a buffer at a time subtracting
	the buffer length from the calculated size. eventually
	it will go negative, since the number of bytes calculated
	is less that the actual number of bytes in the msg
	subtract the number of pad bytes from the last buffer in
	the message to setthe number of actual number of data bytes
	then free any remaining buffers.
	set impi_msg to the new last buffer.

parameters:
	none

returns:
	nothing

globals:
	impi_mlen=
	impi_msg=

calls:
	swab (sys)		to switch top and bottom bytes
	freebuf			to release the last buffer from the message

called by:
	hh

history:

	initial coding 1/7/75 by Steve Holmgren
\f*/

rmovepad()
{
	/*  calculates number of bytes from impleader then runs through impsg buffers
	    adding up counts until number calculated or end of msg is reached.
	    sets impcnt to the min of amt in msg and calculated and discards
	    any excess bytes  */

	register struct netbuf *bfrp;
	register cnt;

	cnt = (imp.bsize>>3)*swab(imp.bcnt);	/* given a bytesize and bytes calc num 8 bit bytes */
	impi_mlen = cnt;		/* setup imp len */
	impi_msg = bfrp = impi_msg->b_qlink;	/* pt at first bfr in msg */
	while( (cnt =- (bfrp->b_len & 0377)) > 0 )	/*get to last bfr with valid data */
		bfrp = bfrp->b_qlink;

	if (cnt < 0)			/* cnt has -(# bytes to discard) */
		bfrp->b_len = (bfrp->b_len & 0377) + cnt;	/* discard extra bytes this buffer */
	while( bfrp->b_qlink != impi_msg )	/* while not pting at frst bfr */
		freebuf(bfrp);
	impi_msg = bfrp;			/* set new handle on msg */
}

/*\fname:
	imphostlink

function:
	Checks to see if the current host and link are in the connection
	table (conn tab). Checks to see if the socket is open, if so
	returns a pointer to the socket. If not in conn tab or socket
	not open returns zero

algorithm:
	if host link in conn tab
		if skt open
			return socket ptr

	return zero

parameters:
	link			link to be checked with current host

returns:
	zero 			if not in conn tab or socket NOT open
	socket ptr		if in conn tab and socket open

globals:
	imp.host
	sktp->r_flags

calls:
	incontab		to see if host link is in conn tab

called by:
	imp_input
	siguser
	allocate

history:

	initial coding 1/7/75 by Steve Holmgren
\f*/

imphostlink( link )
char link;
{
	register sktp;
	if( sktp = incontab((( imp.host << 8 ) | (link & 0377) ),0))
	{
		sktp = sktp->c_siptr;		/* contab returns ptr to entry
						   must get skt pointer 
						*/
			return( sktp );
	}
	return( 0 );
}

/*\fname:
	imp_dwn

function:
	clean up ncp data structures so that an ncpdaemon restart will
	work correctly.

algorithm:
	reset the imp interface
	free any input message
	clean up input variables
	clear out all messages queued for the output side
	reset any rfnm bits
	let the kernel buffer code clean up its own

parameters:
	none

returns:
	nothing

globals:
	impi_msg =
	impi_mlen =
	impi_sockt =
	impi_flush =
	impotab (forward and backward links)
	host_map[-] = 

calls:
	freemsg
	ncp_bfrdwn
	imp_reset
	printf

called by:
	imp_open

history:
	initial coding 6/22/76 by S. F. Holmgren
	modified 4/1/77, S.M. Abraham to fix bug in loop that frees
	all msgs in output queue. It wasn't resetting the msg ptr
	to the next msg in the queue.
	printf changed to 'NCP' from 'IMP' 31AUG77 JSK

\f*/
imp_dwn()
{
	register char *p;

	/* reset the imp interface */
	imp_reset();

	/* cleanup the input side */
	freemsg( impi_msg );
	impi_msg = impi_mlen = impi_sockt = impi_flush = 0;

	/* clean up the output side */
#ifndef UCBUFMOD
	impotab.d_active = 0;
	/* get rid of messages waiting to be output */
	p = impotab.d_actf;
	while (p)
	{
		if( p->b_flags & B_SPEC )	/* this a net message */
			freemsg( p->b_dev );	/* free it */
		else
			iodone( p );		/* sys buffer say done */
		p = p -> b_forw;		/* pt to next msg */
	}

	impotab.d_actf = impotab.d_actl = 0;
#endif UCBUFMOD
#ifdef UCBUFMOD
	freemsg(impoq); impoq = 0;	/* release messages q'ed for output */
#endif UCBUFMOD

	/* clear out any waiting rfnm bits */
	for( p = &host_map[0]; p < &host_map[256/8]; p++ )
		*p = 0;

	printf("\nNCP:Down!\n");	/*JCM & JSK*/

	/* let the net message software clean up */
	ncp_bfrdwn();
}

/*\fname:
	impstrat

function:
	Used to link output buffers into the imp output queue
	for transmission to the network.

algorithm:
	if queue empty put buffer at front. 
	else
	link buffer to end
	if imp output is not active start it up

parameters:
	abp	-	pointer to the buffer to be sent

returns:
	nothing

globals:
	impotab.d_actf=
	impotab.d_actl=
	bp->b_forw=

calls:
	imp_output

called by:
	sndnetbytes
	impopen

history:
	initial coding 1/7/75 by S. F. Holmgren

\f*/
#ifndef UCBUFMOD
impstrat( abp )
struct buf *abp;
{

	register int saveps;
	register struct buf *bp;

	bp = abp;

	bp->b_forw = 0;		/* null forward pointer this buffer */
	bp->av_back = 0;	/* cleared for VDH routine: fillchan */
	saveps = PS->integ;	/* Save PS */
	spl_imp();
		if( impotab.d_actf == 0 )	/* anything in list ?? */
			impotab.d_actf = bp;	/* no make this the first */
		else
			impotab.d_actl->b_forw = bp;	/* make this new last */
		/* set last to this */
		impotab.d_actl = bp;

	if (impotab.d_active == 0)		/* do we need to start the imp? */
		imp_output();		/* yep kick it over */
	PS->integ = saveps;		/* Restore old PS */

}
#endif UCBUFMOD

/*\fname:
	imp_odone

function:
	Check conditions of last output transfer and start
	next output to interface

algorithm:
	Get the first buffer from the output queue
	If there was an error in output, it is indicated, and the
	buffer returned.
	If the buffer embodies a network message( B_SPEC ) and
	the last buffer of that message has not been sent,
		Get to next buffer in net message
	        Update w_count for that buffer
		Update next buffer pointer(av_forw) so next
		time come through things will be easier.
		Decide whether to set endmsg bit on not.
		Start up output side
	otherwise
		get next buffer in output queue
		if this was a net message give it back to the system
		otherwise say that the system buffer( buf.h ) is done
	if there is nothing to do clean up a little
	otherwise
	start up the output side again.

parameters:
	none

returns:
	nothing

globals:
	impotab.d_active
	buffer->b_flags=
	buffer->b_error=
	buffer->b_addr=
	buffer->b_wcount=
	buffer->av_forw=
	buffer->b_blkno=
	impotab->d_actf=

calls:
	imp_output
	freemsg
	iodone

called by:
	imp output interrupt routine

history:
	initial coding 1/7/75 by S. F. Holmgren
	recoded for modularity 15Feb77 JSK

\f*/
#ifndef UCBUFMOD
imp_odone (errbits) char errbits;
{
	register char *buffer;
	register struct devtab *iot;
	register char *msg;

	iot = &impotab;

	buffer = iot->d_actf;		/* pt at first buffer in list */

	if( errbits )	/* timeout errror */
	{
		buffer->b_flags =| B_ERROR;
		buffer->b_error = errbits;
	}
	else	/* if kernel msg and has multi buffers send next buffer */
	if(( buffer->b_flags & B_SPEC )
			&&
		/* this last bfr in msg */
		(buffer->b_blkno & 01))
	{
		/* no we disabled endmsg last time must send some more */
		
		msg = buffer->av_forw;
		/* set next buffer address into header */
		buffer->b_addr = msg->b_data;
		/* set length of that buffer into length field */
		buffer->b_wcount = ( msg->b_len & 0377 );
		/* if this is not the last buffer then disable endmsg */
		buffer->b_blkno = (msg == buffer->b_dev) ? 0 : 1;

		/* update next msg buffer field */
		buffer->av_forw = msg = msg->b_qlink;

		/* send to imp */
		imp_output();

		return;
	}
	iot->d_actf = buffer->b_forw;		/* set top to next */
	/* give msg back -- ptr put in by sndnetbytes */
	if( buffer->b_flags&B_SPEC )
		freemsg( buffer->b_dev );
	else
		iodone( buffer );	/* say done with buffer */

	if( iot->d_actf == 0 )		/* done for awhile?? */
	{
		iot->d_actl = 0;	/* remove queue links */
		iot->d_active = 0;	/* say we are done */
	}
	else
	{	imp_output();		/* do some more */
#		ifdef IMPPRTDEBUG
			prt_odbg();		/* if impdebug set, scan & print leader */
#               endif IMPPRTDEBUG  /* JC McMillan */
	}
}
#endif UCBUFMOD

#ifdef IMPPRTDEBUG
int impodebug 0;

prt_odbg()
{
	register struct buf *bp;
	register char *cnt;
	register char *ldr;
	extern impdebug;

	if ((!impdebug) || (impodebug))  return;

	if((bp = impotab.d_actf) == 0)
		return;			/* return nothing to do */

	ldr = bp->b_addr;
	cnt = bp->b_wcount;
	prt_dbg(cnt<5 ? " HI":"<HH", cnt>9 ? 9:cnt, 3, ldr);
	if ((cnt>9) & (ldr->o_link==0)) prt_dbg("pHH", cnt-9>128? 128:cnt-9, 2, ldr+9);
}
#endif IMPPRTDEBUG /* JC McMillan */
