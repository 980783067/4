from mpi4py import MPI
from dolfinx import fem,mesh
from dolfinx.fem.petsc import LinearProblem
import dolfinx,ufl,numpy as np,inspect
m=mesh.create_unit_square(MPI.COMM_WORLD,12,12)
V=fem.functionspace(m,('Lagrange',1))
u=ufl.TrialFunction(V);v=ufl.TestFunction(V)
exact=fem.Function(V);exact.interpolate(lambda x: 1+x[0]+2*x[1])
facets=mesh.locate_entities_boundary(m,1,lambda x: np.full(x.shape[1],True))
bc=fem.dirichletbc(exact,fem.locate_dofs_topological(V,1,facets))
a=ufl.inner(ufl.grad(u),ufl.grad(v))*ufl.dx
L=fem.Constant(m,0.0)*v*ufl.dx
kwargs=dict(bcs=[bc],petsc_options={'ksp_type':'preonly','pc_type':'lu'})
if 'petsc_options_prefix' in inspect.signature(LinearProblem).parameters:kwargs['petsc_options_prefix']='verify_'
uh=LinearProblem(a,L,**kwargs).solve()
err=float(np.max(np.abs(uh.x.array-exact.x.array)))
assert err<1e-8
np.save('solution.npy',uh.x.array)
print('VERIFIED',dolfinx.__version__,err)
