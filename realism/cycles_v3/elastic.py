# 线弹性悬臂梁：平面应力、准静态加载，不是振动求解
from mpi4py import MPI
from dolfinx import fem,mesh
from dolfinx.fem.petsc import LinearProblem
import numpy as np,ufl,inspect,json
m=mesh.create_rectangle(MPI.COMM_WORLD,[[0.,0.],[.30,.04]],[60,12])
V=fem.functionspace(m,('Lagrange',1,(2,)))
u=ufl.TrialFunction(V);v=ufl.TestFunction(V)
E=70e9;nu=.33;mu=E/(2*(1+nu));lam=E*nu/(1-nu**2)
def eps(w):return ufl.sym(ufl.grad(w))
def sig(w):return 2*mu*eps(w)+lam*ufl.tr(eps(w))*ufl.Identity(2)
fac=mesh.locate_entities_boundary(m,1,lambda x:np.isclose(x[0],0))
bc=fem.dirichletbc(np.zeros(2),fem.locate_dofs_topological(V,1,fac),V)
force=fem.Constant(m,np.array([0.,-1.e6]))
kwargs=dict(bcs=[bc],petsc_options={'ksp_type':'preonly','pc_type':'lu'})
if 'petsc_options_prefix' in inspect.signature(LinearProblem).parameters:kwargs['petsc_options_prefix']='beam_'
uh=LinearProblem(ufl.inner(sig(u),eps(v))*ufl.dx,ufl.dot(force,v)*ufl.dx,**kwargs).solve()
xyz=V.tabulate_dof_coordinates();disp=uh.x.array.reshape(-1,2);assert len(xyz)==len(disp)
tri=np.array([V.dofmap.cell_dofs(i) for i in range(m.topology.index_map(2).size_local)])
assert np.isfinite(disp).all() and np.max(abs(disp[np.isclose(xyz[:,0],0)]))<1e-12
tip=float(np.mean(disp[np.isclose(xyz[:,0],.30),1]));assert tip<0
ref=-1e6*.04*.30**4/(8*E*(.04**3/12))
err=abs((tip-ref)/ref);assert err<.35
np.savez('beam.npz',coords=xyz,faces=tri,displacement=disp)
print(json.dumps({'tip_m':tip,'beam_theory_m':ref,'relative_difference':err,'nodes':len(xyz),'cells':len(tri)}))

