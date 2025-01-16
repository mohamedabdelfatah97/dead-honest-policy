#include <nanobind/nanobind.h>
#include <nanobind/ndarray.h>

#include "batch.hpp"

namespace nb = nanobind;

// Tables that Python owns and C++ reads or fills in.
template <class T, int Columns>
using Table = nb::ndarray<T, nb::shape<-1, Columns>, nb::c_contig, nb::device::cpu>;
template <class T>
using Column = nb::ndarray<T, nb::shape<-1>, nb::c_contig, nb::device::cpu>;

template <class Array>
void check_size(const Batch& batch, const Array& array) {
    if (static_cast<int>(array.shape(0)) != batch.size()) throw std::invalid_argument("wrong number of rows");
}

// noconvert: refuse a table of the wrong type, instead of filling in a copy nobody sees.
NB_MODULE(ghost_house, m) {
    nb::class_<Rules>(m, "Rules")
        .def(nb::init<>())
        .def_rw("turn_limit", &Rules::turn_limit)
        .def_rw("courage", &Rules::courage)
        .def_rw("film", &Rules::film)
        .def_rw("gone_turns", &Rules::gone_turns)
        .def_rw("creak_chance", &Rules::creak_chance)
        .def_rw("ghost_can_fake", &Rules::ghost_can_fake)
        .def_rw("hunter_can_hear", &Rules::hunter_can_hear)
        .def_rw("fakes_are_heard", &Rules::fakes_are_heard);

    nb::class_<Batch>(m, "Batch")
        .def(nb::init<int, const Rules&>())
        .def("size", &Batch::size)
        .def("reset", &Batch::reset)
        .def("ghost_view", [](const Batch& batch, Table<float, ghost_view_size> out) {
            check_size(batch, out);
            batch.write_ghost_views(out.data());
        }, nb::arg("out").noconvert())
        .def("hunter_view", [](const Batch& batch, Table<float, hunter_view_size> out) {
            check_size(batch, out);
            batch.write_hunter_views(out.data());
        }, nb::arg("out").noconvert())
        .def("ghost_legal", [](const Batch& batch, Table<bool, 7> out) {
            check_size(batch, out);
            batch.write_ghost_legal(out.data());
        }, nb::arg("out").noconvert())
        .def("hunter_legal", [](const Batch& batch, Table<bool, 5> out) {
            check_size(batch, out);
            batch.write_hunter_legal(out.data());
        }, nb::arg("out").noconvert())
        .def("ghost_act", [](Batch& batch, Column<const int> actions) {
            check_size(batch, actions);
            batch.act_ghosts(actions.data());
        }, nb::arg("actions").noconvert())
        .def("hunter_act", [](Batch& batch, Column<const int> actions, Column<float> reward, Column<bool> done) {
            check_size(batch, actions);
            check_size(batch, reward);
            check_size(batch, done);
            batch.act_hunters(actions.data(), reward.data(), done.data());
        }, nb::arg("actions").noconvert(), nb::arg("reward").noconvert(), nb::arg("done").noconvert());
}
