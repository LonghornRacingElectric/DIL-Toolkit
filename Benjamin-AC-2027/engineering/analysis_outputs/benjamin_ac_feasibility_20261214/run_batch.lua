-- Four wheels per simulated step. Pure Lua loop keeps FFI crossing outside timing.
-- Rotate through nonidentical combined-slip states. Always consume all outputs.
return function(model, loads, alphas, kappas, gammas, vels, loops, useDynamics)
  local force,advance=model.force,model.advance
  local s0,s1,s2,s3,s4=0,0,0,0,0
  local n=#loads
  local u,v={0,0,0,0},{0,0,0,0}
  local tan=math.tan
  for batch=1,loops do
    for w=1,4 do u[w],v[w]=0,0 end
    for i=1,n,4 do
      for w=1,4 do
        local j=i+w-1
        local f,a,k,g,x=loads[j],alphas[j],kappas[j],gammas[j],vels[j]
        if useDynamics then
          local vy,omega=-tan(a)*x,(1+k)*x/.2008215304297
          u[w],v[w],a,k=advance(u[w],v[w],.003,f,x,vy,omega,g)
        end
        local fx,fy,mx,my,mz=force(f,a,k,g,x)
        s0,s1,s2,s3,s4=s0+fx,s1+fy,s2+mx,s3+my,s4+mz
      end
    end
  end
  return s0,s1,s2,s3,s4
end
