# Crypto and Release: Limitations

1. The time lock relies on a trusted time service. It holds a secret token
   and only releases it at time T. If that service is hacked or its clock is
   wrong, the time lock breaks.
2. The setup machine is trusted. It sees the paper keys once and must delete them.
3. SMS is simulated. We only check that the release message fits in 200 bytes (ours is 110).
4. Centre credentials are random secrets. We do not cover how they are
   delivered safely to centres in real life.
5. Trustee shares are kept in memory in this demo. Real trustees would keep
   them on separate devices.
