class Parent:
    def display(self):
        print("Common method")

class Child1(Parent):
    def child1_method(self):
        print("Child 1 method")

class Child2(Parent):
    def child2_method(self):
        print("Child 2 method")

class Grandchild(Child1, Child2):
    pass

grandchild = Grandchild()
grandchild.display()
grandchild.child1_method()
grandchild.child2_method()
