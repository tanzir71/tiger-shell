kdeconnect_add_plugin(kdeconnect_tigervoice SOURCES tigervoice.cpp)
target_link_libraries(kdeconnect_tigervoice kdeconnectcore Qt::Core Qt::DBus KF6::CoreAddons)
